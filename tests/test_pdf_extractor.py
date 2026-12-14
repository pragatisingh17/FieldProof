
from app.services.pdf_extractor import extract_text_from_pdf
import sys
import fitz
from pathlib import Path

# Add project root to Python's import path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))


# Create a sample PDF inspection report
test_pdf = Path("tests/sample_inspection_report.pdf")

document = fitz.open()
page = document.new_page()

page.insert_text(
    (72, 72),
    "SUNGRID ENERGY - SOLAR INSPECTION REPORT"
)

page.insert_text(
    (72, 110),
    "Equipment ID: SOLAR-001"
)

page.insert_text(
    (72, 140),
    "Inspection: Solar panel visual inspection"
)

page.insert_text(
    (72, 170),
    "Observation: Dust accumulation found on panel surface."
)

page.insert_text(
    (72, 200),
    "Technician: Test Technician"
)

document.save(test_pdf)
document.close()


# Extract text from the sample PDF
result = extract_text_from_pdf(str(test_pdf))


# Display results
print("\nPDF EXTRACTION TEST")
print("-------------------")

print("Filename:", result["filename"])
print("Total pages:", result["total_pages"])
print("Has extractable text:", result["has_extractable_text"])

print("\nExtracted text:")
print(result["full_text"])

print("\nPage details:")
print(result["pages"])
