
from pathlib import Path
from io import BytesIO
from uuid import uuid4
import re
import os

import fitz
from PIL import Image, UnidentifiedImageError

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, Response
from sqlalchemy.exc import SQLAlchemyError

from app.db.database import SessionLocal
from app.models.evidence import Evidence
from app.api.evidence import router as evidence_router

from app.services.storage import (
    upload_evidence_file,
    download_evidence_file,
    delete_evidence_file
)


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="FieldProof API",
    description="Multimodal AI Field-Work Verification Platform",
    version="1.0.0"
)


# --------------------------------------------------
# CORS CONFIGURATION
# --------------------------------------------------

allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "FRONTEND_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(evidence_router)


# --------------------------------------------------
# FILE STORAGE CONFIGURATION
# --------------------------------------------------

# Retained for legacy files uploaded before Supabase migration.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
UPLOAD_DIR = PROJECT_ROOT / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
LAB_REPORT_PATH = PROJECT_ROOT / "docs" / "home-lab-report" / "index.html"

MAX_FILE_SIZE = 10 * 1024 * 1024


# --------------------------------------------------
# HOME ENDPOINT
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "message": "Welcome to FieldProof!",
        "status": "Backend is running"
    }


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health_check():
    return {"status": "healthy"}


# --------------------------------------------------
# PUBLIC HOME LAB REPORT
# --------------------------------------------------

@app.get("/lab-report", response_class=HTMLResponse)
@app.get("/lab-report/", response_class=HTMLResponse)
def public_home_lab_report():
    if not LAB_REPORT_PATH.is_file():
        raise HTTPException(
            status_code=404,
            detail="The public home lab report is not available."
        )

    return FileResponse(
        path=LAB_REPORT_PATH,
        media_type="text/html"
    )


# --------------------------------------------------
# UPLOAD EVIDENCE API
# --------------------------------------------------

@app.post("/api/v1/evidence/upload")
async def upload_evidence(
    technician_name: str = Form(...),
    equipment_id: str = Form(...),
    description: str = Form(""),
    file: UploadFile = File(...)
):

    if not technician_name.strip() or not equipment_id.strip():
        raise HTTPException(
            status_code=400,
            detail="Technician name and equipment ID are required."
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is empty."
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File is too large. Maximum size is 10 MB."
        )

    # --------------------------------------------------
    # VALIDATE PDF
    # --------------------------------------------------

    if content.startswith(b"%PDF-"):

        try:
            document = fitz.open(
                stream=content,
                filetype="pdf"
            )

            page_count = len(document)
            document.close()

            if page_count == 0 or page_count > 100:
                raise HTTPException(
                    status_code=400,
                    detail="PDF must contain between 1 and 100 pages."
                )

            file_type = "application/pdf"
            extension = ".pdf"

            file_details = {
                "pages": page_count
            }

        except HTTPException:
            raise

        except Exception:
            raise HTTPException(
                status_code=400,
                detail="Invalid or unreadable PDF."
            )

    # --------------------------------------------------
    # VALIDATE IMAGE
    # --------------------------------------------------

    else:

        try:
            image = Image.open(BytesIO(content))
            image_format = image.format

            allowed_formats = {
                "JPEG": ".jpg",
                "PNG": ".png",
                "WEBP": ".webp"
            }

            if image_format not in allowed_formats:
                raise HTTPException(
                    status_code=400,
                    detail="Only JPEG, PNG and WEBP images are supported."
                )

            width, height = image.size

            if width * height > 25_000_000:
                raise HTTPException(
                    status_code=400,
                    detail="Image dimensions are too large."
                )

            image.verify()

            extension = allowed_formats[image_format]

            mime_types = {
                "JPEG": "image/jpeg",
                "PNG": "image/png",
                "WEBP": "image/webp"
            }

            file_type = mime_types[image_format]

            file_details = {
                "width": width,
                "height": height
            }

        except HTTPException:
            raise

        except (
            UnidentifiedImageError,
            OSError,
            Image.DecompressionBombError
        ):
            raise HTTPException(
                status_code=400,
                detail="Invalid or unreadable image."
            )

    # --------------------------------------------------
    # GENERATE UNIQUE STORAGE FILENAME
    # --------------------------------------------------

    evidence_id = str(uuid4())
    stored_filename = evidence_id + extension

    # --------------------------------------------------
    # UPLOAD FILE TO SUPABASE STORAGE
    # --------------------------------------------------

    try:
        upload_evidence_file(
            stored_filename=stored_filename,
            content=content,
            content_type=file_type
        )

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Could not upload evidence to cloud storage."
        )

    # --------------------------------------------------
    # SAVE METADATA IN SUPABASE POSTGRESQL
    # --------------------------------------------------

    db = SessionLocal()

    try:
        evidence = Evidence(
            id=evidence_id,
            technician_name=technician_name.strip(),
            equipment_id=equipment_id.strip(),
            description=description.strip(),
            original_filename=file.filename or "unnamed",
            stored_filename=stored_filename,
            file_type=file_type,
            file_size=len(content)
        )

        db.add(evidence)
        db.commit()

    except SQLAlchemyError:
        db.rollback()

        # Roll back cloud upload if database save fails.
        try:
            delete_evidence_file(stored_filename)
        except Exception:
            # Do not hide the original database failure.
            pass

        raise HTTPException(
            status_code=500,
            detail=(
                "Database error. Evidence metadata was not saved. "
                "Please check storage before retrying."
            )
        )

    finally:
        db.close()

    return {
        "message": "Evidence uploaded and saved successfully.",
        "evidence_id": evidence_id,
        "technician_name": technician_name.strip(),
        "equipment_id": equipment_id.strip(),
        "description": description.strip(),
        "original_filename": file.filename or "unnamed",
        "stored_filename": stored_filename,
        "file_type": file_type,
        "file_size_bytes": len(content),
        "file_details": file_details,
        "storage": "supabase",
        "status": "uploaded"
    }


# --------------------------------------------------
# VIEW UPLOADED EVIDENCE
# --------------------------------------------------

@app.get("/api/v1/evidence/{evidence_id}/view")
def view_evidence(evidence_id: str):

    if not re.fullmatch(r"[a-f0-9-]{36}", evidence_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid evidence ID."
        )

    db = SessionLocal()

    try:
        record = db.get(Evidence, evidence_id)

        if record is None:
            raise HTTPException(
                status_code=404,
                detail="Evidence not found."
            )

        stored_filename = record.stored_filename

        # First support files uploaded before the migration.
        local_path = UPLOAD_DIR / stored_filename

        if local_path.is_file():
            return FileResponse(
                path=local_path,
                media_type=record.file_type,
                filename=record.original_filename,
                content_disposition_type="inline"
            )

        # Otherwise retrieve the private object from Supabase.
        try:
            content = download_evidence_file(stored_filename)

        except Exception:
            raise HTTPException(
                status_code=502,
                detail="Could not retrieve evidence from cloud storage."
            )

        safe_filename = Path(
            record.original_filename or "evidence"
        ).name

        return Response(
            content=content,
            media_type=record.file_type,
            headers={
                "Content-Disposition": (
                    f'inline; filename="{safe_filename}"'
                ),
                "Cache-Control": "private, no-store"
            }
        )

    except HTTPException:
        raise

    except SQLAlchemyError:
        raise HTTPException(
            status_code=500,
            detail="Database error while retrieving evidence."
        )

    finally:
        db.close()
