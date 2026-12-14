
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client


# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
UPLOAD_DIR = PROJECT_ROOT / "uploads"

load_dotenv(PROJECT_ROOT / ".env", override=False)


# --------------------------------------------------
# SUPABASE STORAGE SETTINGS
# --------------------------------------------------

def get_storage_settings():
    """
    Read Supabase Storage configuration from .env.
    """

    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

    bucket = os.getenv(
        "SUPABASE_STORAGE_BUCKET",
        "fieldproof-evidence"
    )

    if not url or not key:
        raise RuntimeError(
            "Supabase Storage credentials are not configured. "
            "Check SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY "
            "in your .env file."
        )

    return url, key, bucket


# --------------------------------------------------
# SUPABASE CLIENT
# --------------------------------------------------

def get_storage_client():
    """
    Create a Supabase client using server-side credentials.
    """

    url, key, _ = get_storage_settings()

    return create_client(url, key)


# --------------------------------------------------
# UPLOAD EVIDENCE
# --------------------------------------------------

def upload_evidence_file(
    stored_filename: str,
    content: bytes,
    content_type: str
):
    """
    Upload evidence bytes to the private Supabase bucket.
    """

    _, _, bucket = get_storage_settings()

    if not content:
        raise ValueError("Cannot upload an empty evidence file.")

    try:
        client = get_storage_client()

        result = client.storage.from_(bucket).upload(
            path=stored_filename,
            file=content,
            file_options={
                "content-type": content_type,
                "upsert": "false"
            }
        )

        return result

    except Exception as error:
        raise RuntimeError(
            "Could not upload evidence to Supabase Storage."
        ) from error


# --------------------------------------------------
# DOWNLOAD EVIDENCE
# --------------------------------------------------

def download_evidence_file(stored_filename: str) -> bytes:
    """
    Download an evidence file from Supabase Storage.
    """

    _, _, bucket = get_storage_settings()

    try:
        client = get_storage_client()

        content = client.storage.from_(bucket).download(
            stored_filename
        )

        if not content:
            raise RuntimeError("Downloaded evidence file is empty.")

        return content

    except Exception as error:
        raise RuntimeError(
            "Could not download evidence from Supabase Storage."
        ) from error


# --------------------------------------------------
# DELETE EVIDENCE
# --------------------------------------------------

def delete_evidence_file(stored_filename: str):
    """
    Delete an evidence object from Supabase Storage.
    """

    _, _, bucket = get_storage_settings()

    try:
        client = get_storage_client()

        result = client.storage.from_(bucket).remove(
            [stored_filename]
        )

        return result

    except Exception as error:
        raise RuntimeError(
            "Could not delete evidence from Supabase Storage."
        ) from error


# --------------------------------------------------
# TEMPORARY LOCAL FILE ACCESS
# --------------------------------------------------

@contextmanager
def local_or_remote_evidence_file(stored_filename: str):
    """
    Provide a local file path to existing processing services.

    1. If the file exists in the local uploads folder,
       use that file.
    2. Otherwise, download it from Supabase Storage.
    3. Save the downloaded content temporarily.
    4. Delete the temporary file after processing.

    This allows existing PDF and image processing services
    to work without needing major changes.
    """

    # Prevent path traversal and unexpected filenames.
    if (
        not stored_filename
        or Path(stored_filename).name != stored_filename
        or "/" in stored_filename
        or "\\" in stored_filename
    ):
        raise ValueError("Invalid evidence filename.")

    local_path = UPLOAD_DIR / stored_filename

    # Use an existing local file first.
    if local_path.is_file():
        yield local_path
        return

    # Otherwise, download from Supabase.
    content = download_evidence_file(stored_filename)

    suffix = Path(stored_filename).suffix

    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            suffix=suffix,
            prefix="fieldproof_",
            delete=False
        ) as temporary_file:

            temporary_file.write(content)
            temporary_path = Path(temporary_file.name)

        yield temporary_path

    finally:
        # Remove temporary file after processing.
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()
