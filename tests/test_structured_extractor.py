import json
from pathlib import Path

from app.services.pdf_extractor import extract_text_from_pdf
from app.services.structured_extractor import extract_structured_inspection_data


# Locate the sample PDF
PROJECT_ROOT = Path(__file__).resolve().parents[1]
PDF_PATH = PROJECT_ROOT / "tests" / "sample_inspection_report.pdf"

if not PDF_PATH.exists():
    raise FileNotFoundError(f"Sample PDF not found: {PDF_PATH}")


# Step 1: Extract raw text from the PDF
pdf_result = extract_text_from_pdf(str(PDF_PATH))

if not pdf_result["has_extractable_text"]:
    raise ValueError("No readable text was found in the PDF.")


# Step 2: Convert raw text into structured inspection data
structured_data = extract_structured_inspection_data(
    pdf_result["full_text"]
)


# Step 3: Display the result
print("\n===== STRUCTURED INSPECTION DATA =====")
print(json.dumps(structured_data, indent=4))


# Step 4: Verify expected fields
assert structured_data["equipment_id"] == "SOLAR-001"
assert structured_data["inspection_type"] == "Solar panel visual inspection"
assert structured_data["technician_name"] == "Test Technician"
assert len(structured_data["observations"]) > 0
assert structured_data["extraction_status"] == "complete"

print("\nSUCCESS: All structured extraction checks passed!")
