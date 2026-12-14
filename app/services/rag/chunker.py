
import re
from typing import Any


DEFAULT_CHUNK_SIZE = 900
DEFAULT_OVERLAP = 150


def split_long_paragraph(
    text: str,
    max_chars: int
) -> list[str]:
    words = text.split()
    pieces = []
    current = ""

    for word in words:
        candidate = f"{current} {word}".strip()

        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                pieces.append(current)
            current = word

    if current:
        pieces.append(current)

    return pieces


def split_text_into_chunks(
    text: str,
    max_chars: int = DEFAULT_CHUNK_SIZE,
    overlap_chars: int = DEFAULT_OVERLAP
) -> list[str]:

    if max_chars <= 0:
        raise ValueError("max_chars must be greater than zero.")

    if overlap_chars < 0 or overlap_chars >= max_chars:
        raise ValueError(
            "overlap_chars must be non-negative and smaller than max_chars."
        )

    text = text.strip()

    if not text:
        return []

    paragraphs = [
        paragraph.strip()
        for paragraph in re.split(r"\n\s*\n", text)
        if paragraph.strip()
    ]

    expanded_paragraphs = []

    for paragraph in paragraphs:
        if len(paragraph) > max_chars:
            expanded_paragraphs.extend(
                split_long_paragraph(paragraph, max_chars)
            )
        else:
            expanded_paragraphs.append(paragraph)

    chunks = []
    current = ""

    for paragraph in expanded_paragraphs:
        candidate = f"{current}\n\n{paragraph}".strip()

        if len(candidate) <= max_chars:
            current = candidate
            continue

        if current:
            chunks.append(current)

        if overlap_chars > 0 and current:
            overlap = current[-overlap_chars:].strip()
            current = f"{overlap}\n\n{paragraph}".strip()
        else:
            current = paragraph

        # A paragraph may be longer than the limit after overlap.
        # Keep every generated chunk within the configured limit.
        if len(current) > max_chars:
            pieces = split_long_paragraph(current, max_chars)
            chunks.extend(pieces[:-1])
            current = pieces[-1] if pieces else ""

    if current:
        chunks.append(current)

    return chunks


def split_markdown_sections(markdown_text: str) -> list[dict[str, str]]:
    sections = []
    current_heading = "Introduction"
    current_lines = []

    for line in markdown_text.splitlines():
        heading_match = re.match(r"^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$", line)

        if heading_match:
            body = "\n".join(current_lines).strip()

            if body:
                sections.append({
                    "section_title": current_heading,
                    "content": body
                })

            current_heading = heading_match.group(2).strip()
            current_lines = []
        else:
            current_lines.append(line)

    body = "\n".join(current_lines).strip()

    if body:
        sections.append({
            "section_title": current_heading,
            "content": body
        })

    return sections


def chunk_markdown_document(
    document: dict[str, Any],
    max_chars: int = DEFAULT_CHUNK_SIZE,
    overlap_chars: int = DEFAULT_OVERLAP
) -> list[dict[str, Any]]:

    sections = split_markdown_sections(document["content"])
    chunks = []

    chunk_number = 0

    for section in sections:
        section_chunks = split_text_into_chunks(
            section["content"],
            max_chars=max_chars,
            overlap_chars=overlap_chars
        )

        for section_chunk in section_chunks:
            chunk_number += 1

            chunks.append({
                "chunk_id": f"{document['document_id']}-{chunk_number:04d}",
                "source": document["source"],
                "source_path": document["source_path"],
                "document_type": document["document_type"],
                "page_number": None,
                "section_title": section["section_title"],
                "extraction_method": "markdown",
                "chunk_index": chunk_number,
                "content": section_chunk
            })

    return chunks


def chunk_pdf_manual(
    manual: dict[str, Any],
    max_chars: int = DEFAULT_CHUNK_SIZE,
    overlap_chars: int = DEFAULT_OVERLAP
) -> list[dict[str, Any]]:

    chunks = []
    chunk_number = 0

    for page in manual["pages"]:
        page_chunks = split_text_into_chunks(
            page["content"],
            max_chars=max_chars,
            overlap_chars=overlap_chars
        )

        for page_chunk in page_chunks:
            chunk_number += 1

            chunks.append({
                "chunk_id": (
                    f"{manual['document_id']}-"
                    f"p{page['page_number']}-"
                    f"{chunk_number:04d}"
                ),
                "source": page["source"],
                "source_path": page["source_path"],
                "document_type": manual["document_type"],
                "page_number": page["page_number"],
                "section_title": None,
                "extraction_method": page["extraction_method"],
                "chunk_index": chunk_number,
                "content": page_chunk
            })

    return chunks
