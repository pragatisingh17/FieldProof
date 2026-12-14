
import os
import shutil
from pathlib import Path
from io import BytesIO

import fitz
import pytesseract

from PIL import Image, ImageOps


def configure_tesseract():
    """
    Locate Tesseract on Windows or Linux.

    TESSERACT_CMD can override automatic discovery.
    This is called only when OCR is actually required.
    """

    configured_path = os.getenv("TESSERACT_CMD")

    if configured_path:
        executable = Path(configured_path)

        if executable.is_file():
            pytesseract.pytesseract.tesseract_cmd = str(executable)
            return

        raise FileNotFoundError(
            f"Tesseract executable not found at TESSERACT_CMD: "
            f"{configured_path}"
        )

    discovered_path = shutil.which("tesseract")

    if discovered_path:
        pytesseract.pytesseract.tesseract_cmd = discovered_path
        return

    windows_path = Path(
        r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    )

    if windows_path.is_file():
        pytesseract.pytesseract.tesseract_cmd = str(windows_path)
        return

    raise FileNotFoundError(
        "Tesseract OCR is not installed or could not be located. "
        "Install Tesseract and ensure it is available on PATH."
    )


def extract_text_from_pdf(file_path: str) -> dict:
    """
    Extract text from a PDF.

    Uses normal text extraction first.
    Uses Tesseract OCR when a page has no selectable text.
    """

    pdf_path = Path(file_path)

    if not pdf_path.exists():
        raise FileNotFoundError("PDF file not found.")

    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported.")

    extracted_pages = []

    document = fitz.open(pdf_path)

    try:
        for page_number, page in enumerate(document, start=1):

            # Attempt normal PDF text extraction first.
            page_text = page.get_text("text").strip()

            extraction_method = "text"

            # Use OCR only if the page has no selectable text.
            if not page_text:

                extraction_method = "ocr"

                # Locate Tesseract only when OCR is needed.
                configure_tesseract()

                pixmap = page.get_pixmap(
                    matrix=fitz.Matrix(2, 2),
                    colorspace=fitz.csRGB,
                    alpha=False
                )

                image_bytes = pixmap.tobytes("png")

                image = Image.open(
                    BytesIO(image_bytes)
                )

                try:
                    image = ImageOps.grayscale(image)
                    image = ImageOps.autocontrast(image)

                    page_text = pytesseract.image_to_string(
                        image,
                        lang="eng"
                    ).strip()

                finally:
                    image.close()

            extracted_pages.append({
                "page_number": page_number,
                "text": page_text,
                "extraction_method": extraction_method
            })

        full_text = "\n".join(
            page["text"]
            for page in extracted_pages
        )

        has_extractable_text = any(
            page["text"].strip()
            for page in extracted_pages
        )

        return {
            "filename": pdf_path.name,
            "total_pages": len(document),
            "full_text": full_text,
            "pages": extracted_pages,
            "has_extractable_text": has_extractable_text
        }

    finally:
        document.close()
