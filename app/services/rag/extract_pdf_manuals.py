
import json
from pathlib import Path

from app.services.rag.pdf_manual_loader import load_all_pdf_manuals


PROJECT_ROOT = Path(__file__).resolve().parents[3]

OUTPUT_DIRECTORY = PROJECT_ROOT / "data"
OUTPUT_FILE = OUTPUT_DIRECTORY / "extracted_manuals.json"


def extract_all_manuals():
    print("Starting PDF manual extraction...", flush=True)

    result = load_all_pdf_manuals()

    OUTPUT_DIRECTORY.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            result,
            file,
            indent=2,
            ensure_ascii=False
        )

    print("\nPDF EXTRACTION COMPLETED")
    print("Manuals extracted:", result["total_manuals"])
    print("Failed manuals:", len(result["failed_manuals"]))
    print("Output file:", OUTPUT_FILE)


if __name__ == "__main__":
    extract_all_manuals()
