
import json
from pathlib import Path

from app.services.rag.chunker import (
    chunk_markdown_document,
    chunk_pdf_manual
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]

PROCEDURES_DIRECTORY = (
    PROJECT_ROOT / "knowledge_base" / "inspection_procedures"
)

EXTRACTED_PDF_FILE = (
    PROJECT_ROOT / "data" / "extracted_manuals.json"
)

OUTPUT_DIRECTORY = PROJECT_ROOT / "data"

OUTPUT_FILE = OUTPUT_DIRECTORY / "chunks.json"

CHUNK_SIZE = 900
CHUNK_OVERLAP = 150


def load_markdown_documents() -> list[dict]:
    if not PROCEDURES_DIRECTORY.exists():
        raise FileNotFoundError(
            f"Procedure directory not found: {PROCEDURES_DIRECTORY}"
        )

    markdown_files = sorted(
        PROCEDURES_DIRECTORY.glob("*.md")
    )

    if not markdown_files:
        raise ValueError("No Markdown procedure documents found.")

    documents = []

    for file_path in markdown_files:
        content = file_path.read_text(encoding="utf-8").strip()

        if not content:
            print(f"Skipping empty document: {file_path.name}")
            continue

        documents.append({
            "document_id": file_path.stem,
            "source": file_path.name,
            "source_path": str(file_path),
            "document_type": "inspection_procedure",
            "content": content
        })

        print(f"Loaded procedure: {file_path.name}")

    return documents


def load_extracted_pdf_manuals() -> list[dict]:
    if not EXTRACTED_PDF_FILE.is_file():
        raise FileNotFoundError(
            f"Extracted PDF data not found: {EXTRACTED_PDF_FILE}"
        )

    with EXTRACTED_PDF_FILE.open(
        "r",
        encoding="utf-8"
    ) as file:
        data = json.load(file)

    manuals = data.get("manuals", [])

    if not manuals:
        raise ValueError("No extracted PDF manuals found.")

    for manual in manuals:
        if not manual.get("pages"):
            raise ValueError(
                f"No extracted pages in {manual.get('filename')}"
            )

    print(f"Loaded {len(manuals)} extracted PDF manual(s).")

    return manuals


def build_all_chunks() -> dict:
    print("\nFIELDPROOF DOCUMENT CHUNKING")
    print("============================\n")

    markdown_documents = load_markdown_documents()

    pdf_manuals = load_extracted_pdf_manuals()

    all_chunks = []

    for document in markdown_documents:
        document_chunks = chunk_markdown_document(
            document,
            max_chars=CHUNK_SIZE,
            overlap_chars=CHUNK_OVERLAP
        )

        all_chunks.extend(document_chunks)

        print(
            f"Chunked {document['source']}: "
            f"{len(document_chunks)} chunks"
        )

    for manual in pdf_manuals:
        manual_chunks = chunk_pdf_manual(
            manual,
            max_chars=CHUNK_SIZE,
            overlap_chars=CHUNK_OVERLAP
        )

        all_chunks.extend(manual_chunks)

        print(
            f"Chunked {manual['filename']}: "
            f"{len(manual_chunks)} chunks"
        )

    if not all_chunks:
        raise RuntimeError("No document chunks were generated.")

    chunk_ids = [chunk["chunk_id"] for chunk in all_chunks]

    if len(chunk_ids) != len(set(chunk_ids)):
        raise RuntimeError("Duplicate chunk IDs detected.")

    result = {
        "project": "FieldProof",
        "chunk_size": CHUNK_SIZE,
        "chunk_overlap": CHUNK_OVERLAP,
        "total_chunks": len(all_chunks),
        "chunks": all_chunks
    }

    OUTPUT_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            result,
            file,
            indent=2,
            ensure_ascii=False
        )

    print("\nCHUNKING COMPLETED")
    print("==================")
    print("Total Markdown documents:", len(markdown_documents))
    print("Total PDF manuals:", len(pdf_manuals))
    print("Total chunks:", len(all_chunks))
    print("Output:", OUTPUT_FILE)

    return result


if __name__ == "__main__":
    build_all_chunks()
