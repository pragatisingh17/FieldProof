
import json

from app.db.database import SessionLocal
from app.models.evidence import Evidence

from app.services.inspection_requirements import (
    get_inspection_requirements
)

from app.services.requirement_verifier import (
    verify_evidence_against_requirements
)


EVIDENCE_ID = "4c8ef496-ac25-4d90-bd6b-1065c2f7195f"


def main():
    db = SessionLocal()

    try:
        print("Retrieving evidence from Supabase...")

        record = db.get(Evidence, EVIDENCE_ID)

        if record is None:
            raise ValueError(
                "Evidence record not found in Supabase."
            )

        if not record.ai_analysis:
            raise ValueError(
                "No saved AI image analysis exists for this record."
            )

        print("Evidence retrieved successfully!")

        requirements = get_inspection_requirements()

        print(
            "Inspection requirements loaded:",
            len(requirements)
        )

        print("\nStarting AI requirement verification...")

        result = verify_evidence_against_requirements(
            evidence_id=record.id,
            original_filename=record.original_filename,
            ai_analysis=record.ai_analysis,
            requirements=requirements
        )

        print("\nVERIFICATION REPORT")
        print("=" * 60)

        print(
            json.dumps(
                result,
                indent=4,
                ensure_ascii=False
            )
        )

        print("\nVerification completed successfully!")

    finally:
        db.close()


if __name__ == "__main__":
    main()
