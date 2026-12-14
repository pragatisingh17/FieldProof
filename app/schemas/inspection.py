
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class InspectionExtraction(BaseModel):
    """
    Validated structure for extracted inspection report data.
    """

    model_config = ConfigDict(extra="forbid")

    equipment_id: str | None = None

    inspection_type: str | None = None

    observations: list[str] = Field(default_factory=list)

    technician_name: str | None = None

    missing_fields: list[str] = Field(default_factory=list)

    extraction_status: Literal["complete", "incomplete"]

    @field_validator(
        "equipment_id",
        "inspection_type",
        "technician_name",
        mode="before"
    )
    @classmethod
    def clean_optional_text(cls, value):
        if value is None:
            return None

        if not isinstance(value, str):
            raise ValueError("This field must contain text.")

        value = value.strip()

        return value if value else None

    @field_validator("observations")
    @classmethod
    def clean_observations(cls, values):
        cleaned = []

        for value in values:
            if not isinstance(value, str):
                raise ValueError("Every observation must be text.")

            value = value.strip()

            if value:
                cleaned.append(value)

        return cleaned

    @field_validator("missing_fields")
    @classmethod
    def clean_missing_fields(cls, values):
        return list(dict.fromkeys(values))

    @model_validator(mode="after")
    def validate_extraction_status(self):
        if self.extraction_status == "complete" and self.missing_fields:
            raise ValueError(
                "A complete extraction cannot have missing fields."
            )

        if self.extraction_status == "incomplete" and not self.missing_fields:
            raise ValueError(
                "An incomplete extraction must identify missing fields."
            )

        return self
