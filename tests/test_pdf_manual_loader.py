
from pathlib import Path

from app.services.rag.pdf_manual_loader import load_pdf_manual


PROJECT_ROOT = Path(__file__).resolve().parents[1]

TEST_PDF = (
    PROJECT_ROOT
    / "knowledge_base"
    / "manuals"
    / "solar_inspection_manual.pdf"
)


def test_pdf_manual_loading():
    result = load_pdf_manual(TEST_PDF)

    print("\nPDF MANUAL EXTRACTION TEST")
    print("--------------------------")
    print("Filename:", result["filename"])
    print("Total pages:", result["total_pages"])
    print("Extracted pages:", result["extracted_pages"])

    for page in result["pages"]:
        print("\nPage:", page["page_number"])
        print("Method:", page["extraction_method"])
        print("Content:", page["content"][:500])

    assert result["total_pages"] > 0
    assert result["extracted_pages"] > 0
    assert result["pages"][0]["content"]

    print("\nPDF manual loading test passed!")


if __name__ == "__main__":
    test_pdf_manual_loading()
