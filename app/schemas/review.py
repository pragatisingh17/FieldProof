from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reviewer_name: str = Field(min_length=2, max_length=255)

    decision: Literal["approved", "rejected"]

    reason: str | None = Field(default=None, max_length=5000)

    @field_validator("reviewer_name")
    @classmethod
    def validate_reviewer_name(cls, value: str) -> str:
        value = value.strip()

        if len(value) < 2:
            raise ValueError("Reviewer name must contain at least 2 characters.")

        return value

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str | None) -> str | None:
        if value is None:
            return None

        value = value.strip()
        return value or None
