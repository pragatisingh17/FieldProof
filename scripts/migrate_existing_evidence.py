
from app.services.storage import (
    get_storage_client,
    get_storage_settings,
    upload_evidence_file,
    download_evidence_file
)
from app.models.evidence import Evidence
from app.db.database import SessionLocal
import hashlib
import sys
from pathlib import Path

from sqlalchemy import select

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))


UPLOAD_DIR = PROJECT_ROOT / "uploads"


def calculate_sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def get_existing_storage_objects():
    """
    Retrieve existing objects from the configured bucket.
    """

    client = get_storage_client()
    _, _, bucket = get_storage_settings()

    result = client.storage.from_(bucket).list(
        path="",
        options={
            "limit": 100,
            "offset": 0
        }
    )

    return {
        item["name"]
        for item in result
        if item.get("name")
    }


def migrate_existing_evidence():
    print("=" * 60)
    print("FIELDPROOF SUPABASE EVIDENCE MIGRATION")
    print("=" * 60)

    if not UPLOAD_DIR.is_dir():
        raise RuntimeError(
            f"Uploads directory not found: {UPLOAD_DIR}"
        )

    db = SessionLocal()

    uploaded_count = 0
    verified_count = 0
    skipped_count = 0

    try:
        # Retrieve database records.
        records = db.execute(
            select(Evidence)
        ).scalars().all()

        print("Database evidence records:", len(records))

        # Retrieve existing remote objects.
        existing_objects = get_existing_storage_objects()

        print("Existing Supabase objects:", len(existing_objects))

        for record in records:

            filename = record.stored_filename

            if not filename:
                print(
                    "ERROR: Evidence record has no stored filename:",
                    record.id
                )
                raise RuntimeError(
                    "Migration stopped because a database filename is missing."
                )

            # Prevent unexpected paths.
            if Path(filename).name != filename:
                raise RuntimeError(
                    f"Unsafe stored filename detected: {filename}"
                )

            local_path = UPLOAD_DIR / filename

            if not local_path.is_file():
                print("MISSING LOCAL FILE:", filename)
                raise RuntimeError(
                    "Migration stopped because a referenced local file is missing."
                )

            original_content = local_path.read_bytes()

            original_hash = calculate_sha256(original_content)

            print()
            print("Processing:", filename)
            print("Local size:", len(original_content), "bytes")

            # Check whether the object already exists remotely.
            if filename in existing_objects:

                print("Already exists in Supabase. Checking contents.")

                remote_content = download_evidence_file(filename)

                remote_hash = calculate_sha256(remote_content)

                if original_hash != remote_hash:
                    raise RuntimeError(
                        f"SHA-256 mismatch for existing object: {filename}. "
                        "No overwrite was performed."
                    )

                print("Existing object integrity: VERIFIED")
                skipped_count += 1

            else:

                print("Uploading to Supabase...")

                upload_evidence_file(
                    stored_filename=filename,
                    content=original_content,
                    content_type=record.file_type
                )

                uploaded_count += 1

                print("Upload successful. Downloading for verification.")

                remote_content = download_evidence_file(filename)

                remote_hash = calculate_sha256(remote_content)

                if original_hash != remote_hash:
                    raise RuntimeError(
                        f"SHA-256 mismatch after upload: {filename}"
                    )

                print("Upload integrity: VERIFIED")

                existing_objects.add(filename)

            verified_count += 1

        # Report local files that have no matching database record.
        referenced_files = {
            record.stored_filename
            for record in records
            if record.stored_filename
        }

        local_files = {
            path.name
            for path in UPLOAD_DIR.iterdir()
            if path.is_file()
        }

        unreferenced_files = local_files - referenced_files

        print()
        print("=" * 60)
        print("MIGRATION SUMMARY")
        print("=" * 60)
        print("Database records checked:", len(records))
        print("New objects uploaded:", uploaded_count)
        print("Existing objects skipped:", skipped_count)
        print("Objects verified:", verified_count)
        print("Unreferenced local files:", len(unreferenced_files))

        if unreferenced_files:
            for filename in sorted(unreferenced_files):
                print("Unreferenced:", filename)

        print()
        print("MIGRATION VERIFICATION COMPLETED.")
        print("Local originals have NOT been deleted.")

    finally:
        db.close()


if __name__ == "__main__":
    try:
        migrate_existing_evidence()

    except Exception as error:
        print()
        print("MIGRATION STOPPED.")
        print("Reason:", str(error))
        print("Local originals remain untouched.")
        raise
