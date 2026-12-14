
from app.services.rag.chunker import (
    split_text_into_chunks,
    split_markdown_sections
)

from app.services.rag.build_chunks import build_all_chunks


def test_text_chunking():
    text = (
        "Solar panel inspection requires careful observation. " * 35
    )

    chunks = split_text_into_chunks(
        text,
        max_chars=300,
        overlap_chars=50
    )

    assert len(chunks) > 1
    assert all(len(chunk) <= 300 for chunk in chunks)
    assert all(chunk.strip() for chunk in chunks)

    print("Text chunking test passed.")


def test_markdown_section_detection():
    markdown = """
# Introduction

This is the introduction.

## Surface Inspection

Check the panel surface.

## Safety

Follow safety procedures.
"""

    sections = split_markdown_sections(markdown)

    assert len(sections) == 3
    assert sections[0]["section_title"] == "Introduction"
    assert sections[1]["section_title"] == "Surface Inspection"
    assert sections[2]["section_title"] == "Safety"

    print("Markdown section detection test passed.")


def test_complete_document_pipeline():
    result = build_all_chunks()

    chunks = result["chunks"]

    assert result["total_chunks"] > 0

    markdown_chunks = [
        chunk for chunk in chunks
        if chunk["document_type"] == "inspection_procedure"
    ]

    pdf_chunks = [
        chunk for chunk in chunks
        if chunk["document_type"] == "pdf_manual"
    ]

    assert markdown_chunks, "No Markdown chunks were generated."
    assert pdf_chunks, "No PDF chunks were generated."

    for chunk in chunks:
        assert chunk["chunk_id"]
        assert chunk["source"]
        assert chunk["source_path"]
        assert chunk["content"].strip()
        assert chunk["extraction_method"]

    assert all(
        chunk["page_number"] is not None
        for chunk in pdf_chunks
    )

    assert all(
        chunk["section_title"]
        for chunk in markdown_chunks
    )

    print("\nComplete document pipeline test passed!")
    print("Markdown chunks:", len(markdown_chunks))
    print("PDF chunks:", len(pdf_chunks))
    print("Total chunks:", len(chunks))


if __name__ == "__main__":
    test_text_chunking()
    test_markdown_section_detection()
    test_complete_document_pipeline()

    print("\nALL CHUNKING TESTS PASSED!")
