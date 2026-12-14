from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


VerificationStatus = Literal[
    "supported",
    "missing",
    "unclear",
    "contradictory",
    "not_applicable"
]


class ManualCitation(BaseModel):
    """
    Traceable reference to an actual retrieved manual chunk.
    """

    model_config = ConfigDict(extra="forbid")

    chunk_id: str
    source: str
    section_title: str | None = None
    page_number: int | None = None


class RequirementAssessment(BaseModel):
    """
    Assessment of one inspection requirement.
    """

    model_config = ConfigDict(extra="forbid")

    requirement_id: str
    title: str
    status: VerificationStatus
    reasoning: str
    evidence_reference: str | None = None
    suggested_action: str

    manual_context_status: Literal[
        "available",
        "insufficient_context"
    ] = "insufficient_context"

    manual_citations: list[ManualCitation] = Field(
        default_factory=list
    )


class VerificationReport(BaseModel):
    """
    Complete requirement verification report.
    """

    model_config = ConfigDict(extra="forbid")

    evidence_id: str
    overall_summary: str

    assessments: list[RequirementAssessment] = Field(
        default_factory=list
    )

    human_review_required: bool = True
