
from pathlib import Path

from app.services.pdf_extractor import extract_text_from_pdf


PROJECT_ROOT = Path(__file__).resolve().parents[3]

MANUALS_DIRECTORY = PROJECT_ROOT / "knowledge_base" / "manuals"


def load_pdf_manual(file_path: str | Path) -> dict:
    pdf_path = Path(file_path)

    if not pdf_path.is_absolute():
        pdf_path = PROJECT_ROOT / pdf_path

    if not pdf_path.is_file():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported.")

    extracted = extract_text_from_pdf(str(pdf_path))

    pages = []

    for page in extracted["pages"]:
        page_text = page["text"].strip()

        if not page_text:
            continue

        pages.append({
            "source": pdf_path.name,
            "source_path": str(pdf_path),
            "page_number": page["page_number"],
            "extraction_method": page["extraction_method"],
            "content": page_text
        })

    if not pages:
        raise ValueError(f"No readable text found in {pdf_path.name}")

    return {
        "document_id": pdf_path.stem,
        "filename": pdf_path.name,
        "source_path": str(pdf_path),
        "document_type": "pdf_manual",
        "total_pages": extracted["total_pages"],
        "extracted_pages": len(pages),
        "pages": pages
    }


def load_all_pdf_manuals() -> dict:
    if not MANUALS_DIRECTORY.exists():
        raise FileNotFoundError(
            f"Manuals folder not found: {MANUALS_DIRECTORY}"
        )

    pdf_files = sorted(MANUALS_DIRECTORY.glob("*.pdf"))

    if not pdf_files:
        raise ValueError(
            f"No PDF manuals found in {MANUALS_DIRECTORY}"
        )

    loaded_manuals = []
    failed_manuals = []

    for pdf_path in pdf_files:
        try:
            manual = load_pdf_manual(pdf_path)
            loaded_manuals.append(manual)

            print(
                f"Loaded {manual['filename']} "
                f"({manual['extracted_pages']} pages)",
                flush=True
            )

        except Exception as error:
            failed_manuals.append({
                "filename": pdf_path.name,
                "error": str(error)
            })

            print(
                f"Failed: {pdf_path.name}: {error}",
                flush=True
            )

    if not loaded_manuals:
        raise RuntimeError(
            f"No manuals loaded successfully: {failed_manuals}"
        )

    return {
        "manuals": loaded_manuals,
        "total_manuals": len(loaded_manuals),
        "failed_manuals": failed_manuals
    }
