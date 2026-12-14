import json
import unittest
from unittest.mock import patch

from pydantic import ValidationError

from app.schemas.verification import VerificationReport
from app.services.inspection_requirements import get_inspection_requirements
from app.services.requirement_verifier import (
    retrieve_requirement_context,
    validate_verification_response
)


EVIDENCE_ID = "offline-test-evidence-001"
FILENAME = "sample_inspection.jpg"


def make_context(requirements):
    """Build deterministic fake retrieved chunks for offline tests."""

    context = {}

    for index, requirement in enumerate(requirements):
        requirement_id = requirement["requirement_id"]

        context[requirement_id] = [{
            "chunk_id": f"test-chunk-{index + 1}",
            "source": "test_manual.pdf",
            "section_title": "Test inspection section",
            "page_number": index + 1,
            "content": "Example inspection procedure."
        }]

    return context


def make_response(requirements, statuses=None, citations=None):
    statuses = statuses or {}
    citations = citations or {}

    assessments = []

    for requirement in requirements:
        requirement_id = requirement["requirement_id"]

        assessments.append({
            "requirement_id": requirement_id,
            "title": requirement["title"],
            "status": statuses.get(requirement_id, "unclear"),
            "reasoning": "Offline test reasoning.",
            "evidence_reference": FILENAME,
            "suggested_action": "Manager should review this evidence.",
            "manual_citation_ids": citations.get(requirement_id, [])
        })

    return json.dumps({
        "evidence_id": EVIDENCE_ID,
        "overall_summary": "Offline verification test.",
        "assessments": assessments,
        "human_review_required": False
    })


class VerificationValidationTests(unittest.TestCase):

    def setUp(self):
        self.requirements = get_inspection_requirements()
        self.context = make_context(self.requirements)

    def validate(self, response, context=None):
        return validate_verification_response(
            response_text=response,
            evidence_id=EVIDENCE_ID,
            original_filename=FILENAME,
            requirements=self.requirements,
            context_by_requirement=(
                self.context if context is None else context
            )
        )

    def test_all_five_statuses_are_accepted(self):
        statuses = [
            "supported",
            "missing",
            "unclear",
            "contradictory",
            "not_applicable"
        ]

        status_map = {
            requirement["requirement_id"]: statuses[index]
            for index, requirement in enumerate(self.requirements)
        }

        report = self.validate(make_response(
            self.requirements,
            statuses=status_map
        ))

        returned_statuses = {
            item["status"] for item in report["assessments"]
        }

        self.assertEqual(returned_statuses, set(statuses))
        print("PASS: All five verification statuses.")

    def test_every_requirement_is_present_once(self):
        report = self.validate(make_response(self.requirements))

        self.assertEqual(
            len(report["assessments"]),
            len(self.requirements)
        )

        returned_ids = [
            item["requirement_id"]
            for item in report["assessments"]
        ]

        self.assertEqual(
            set(returned_ids),
            {item["requirement_id"] for item in self.requirements}
        )
        print("PASS: Exact requirement coverage.")

    def test_real_retrieved_citation_is_resolved(self):
        first_id = self.requirements[0]["requirement_id"]

        response = make_response(
            self.requirements,
            citations={first_id: ["test-chunk-1"]}
        )

        report = self.validate(response)
        assessment = next(
            item for item in report["assessments"]
            if item["requirement_id"] == first_id
        )

        self.assertEqual(
            assessment["manual_citations"][0]["chunk_id"],
            "test-chunk-1"
        )
        self.assertEqual(
            assessment["manual_context_status"],
            "available"
        )
        print("PASS: Real citation resolution.")

    def test_fabricated_citation_is_rejected(self):
        first_id = self.requirements[0]["requirement_id"]

        response = make_response(
            self.requirements,
            citations={first_id: ["fabricated-chunk-999"]}
        )

        with self.assertRaisesRegex(ValueError, "Unverified citation"):
            self.validate(response)

        print("PASS: Fabricated citation rejected.")

    def test_cross_requirement_citation_is_rejected(self):
        first_id = self.requirements[0]["requirement_id"]

        # Chunk 2 belongs to requirement 2, not requirement 1.
        response = make_response(
            self.requirements,
            citations={first_id: ["test-chunk-2"]}
        )

        with self.assertRaisesRegex(ValueError, "Unverified citation"):
            self.validate(response)

        print("PASS: Cross-requirement citation rejected.")

    def test_duplicate_citations_are_deduplicated(self):
        first_id = self.requirements[0]["requirement_id"]

        response = make_response(
            self.requirements,
            citations={
                first_id: ["test-chunk-1", "test-chunk-1"]
            }
        )

        report = self.validate(response)

        assessment = next(
            item for item in report["assessments"]
            if item["requirement_id"] == first_id
        )

        self.assertEqual(len(assessment["manual_citations"]), 1)
        print("PASS: Duplicate citations deduplicated.")

    def test_missing_manual_context_is_reported(self):
        empty_context = {
            requirement["requirement_id"]: []
            for requirement in self.requirements
        }

        report = self.validate(
            make_response(self.requirements),
            context=empty_context
        )

        for assessment in report["assessments"]:
            self.assertEqual(
                assessment["manual_context_status"],
                "insufficient_context"
            )
            self.assertEqual(assessment["manual_citations"], [])

        print("PASS: Missing manual context handled.")

    def test_human_review_is_always_required(self):
        report = self.validate(make_response(self.requirements))

        self.assertTrue(report["human_review_required"])
        print("PASS: Human review is mandatory.")

    def test_wrong_evidence_id_is_rejected(self):
        data = json.loads(make_response(self.requirements))
        data["evidence_id"] = "wrong-evidence"

        with self.assertRaisesRegex(ValueError, "incorrect evidence ID"):
            self.validate(json.dumps(data))

        print("PASS: Incorrect evidence ID rejected.")

    def test_missing_requirement_is_rejected(self):
        data = json.loads(make_response(self.requirements))
        data["assessments"].pop()

        with self.assertRaisesRegex(ValueError, "exactly one assessment"):
            self.validate(json.dumps(data))

        print("PASS: Missing assessment rejected.")

    def test_invalid_status_is_rejected(self):
        first_id = self.requirements[0]["requirement_id"]

        response = make_response(
            self.requirements,
            statuses={first_id: "approved"}
        )

        with self.assertRaises(ValidationError):
            self.validate(response)

        print("PASS: Invalid status rejected.")

    def test_invalid_json_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "invalid verification JSON"):
            self.validate("{not-valid-json")

        print("PASS: Invalid JSON rejected.")

    @patch(
        "app.services.requirement_verifier.hybrid_search"
    )
    def test_retrieval_runs_separately_for_each_requirement(
        self,
        mock_search
    ):
        mock_search.return_value = [{
            "chunk_id": "retrieved-test-chunk",
            "source": "manual.pdf",
            "section_title": "Test section",
            "page_number": 1,
            "content": "Test procedure."
        }]

        context = retrieve_requirement_context(self.requirements)

        self.assertEqual(mock_search.call_count, len(self.requirements))
        self.assertEqual(len(context), len(self.requirements))

        for requirement in self.requirements:
            self.assertEqual(
                len(context[requirement["requirement_id"]]),
                1
            )

        print("PASS: Independent retrieval for every requirement.")


if __name__ == "__main__":
    unittest.main(verbosity=2)
