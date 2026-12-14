
import re

from app.schemas.inspection import InspectionExtraction


def extract_field(text: str, field_name: str):
    """
    Extract a single labeled field from inspection report text.
    """

    pattern = rf"^\s*{re.escape(field_name)}\s*:\s*(.*?)\s*$"

    match = re.search(
        pattern,
        text,
        flags=re.IGNORECASE | re.MULTILINE
    )

    if match:
        return match.group(1).strip()

    return None


def extract_observations(text: str):
    """
    Extract all Observation fields from the report.
    """

    pattern = r"^\s*Observation\s*:\s*(.*?)\s*$"

    matches = re.findall(
        pattern,
        text,
        flags=re.IGNORECASE | re.MULTILINE
    )

    return [
        observation.strip()
        for observation in matches
        if observation.strip()
    ]


def extract_structured_inspection_data(text: str) -> dict:
    """
    Extract inspection fields and validate them using Pydantic.
    """

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Inspection report text cannot be empty.")

    equipment_id = extract_field(text, "Equipment ID")

    inspection_type = extract_field(text, "Inspection")

    technician_name = extract_field(text, "Technician")

    observations = extract_observations(text)

    missing_fields = []

    if not equipment_id:
        missing_fields.append("equipment_id")

    if not inspection_type:
        missing_fields.append("inspection_type")

    if not observations:
        missing_fields.append("observations")

    if not technician_name:
        missing_fields.append("technician_name")

    extraction_status = (
        "complete" if not missing_fields else "incomplete"
    )

    extracted_data = {
        "equipment_id": equipment_id,
        "inspection_type": inspection_type,
        "observations": observations,
        "technician_name": technician_name,
        "missing_fields": missing_fields,
        "extraction_status": extraction_status
    }

    # Validate the extracted data with Pydantic
    validated_data = InspectionExtraction.model_validate(
        extracted_data
    )

    return validated_data.model_dump()
