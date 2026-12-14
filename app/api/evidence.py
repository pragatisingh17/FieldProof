
from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError, IntegrityError

from app.db.database import SessionLocal
from app.models.evidence import Evidence

from app.services.storage import local_or_remote_evidence_file

from app.services.pdf_extractor import extract_text_from_pdf
from app.services.structured_extractor import (
    extract_structured_inspection_data
)
from app.services.image_analyzer import analyze_solar_panel_image

from app.services.inspection_requirements import (
    get_inspection_requirements
)

from app.services.requirement_verifier import (
    verify_evidence_against_requirements
)


router = APIRouter(
    prefix="/api/v1/evidence",
    tags=["Evidence Management"]
)


# --------------------------------------------------
# 1. GET ALL EVIDENCE RECORDS
# --------------------------------------------------

@router.get("/")
def get_all_evidence(
    equipment_id: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100)
):
    db = SessionLocal()

    try:
        statement = select(Evidence).order_by(
            Evidence.uploaded_at.desc()
        )

        if equipment_id:
            statement = statement.where(
                Evidence.equipment_id == equipment_id
            )

        statement = statement.limit(limit)

        records = db.execute(statement).scalars().all()

        return {
            "total": len(records),
            "evidence": [
                {
                    "id": record.id,
                    "technician_name": record.technician_name,
                    "equipment_id": record.equipment_id,
                    "description": record.description,
                    "original_filename": record.original_filename,
                    "file_type": record.file_type,
                    "file_size": record.file_size,
                    "uploaded_at": (
                        record.uploaded_at.isoformat()
                        if record.uploaded_at else None
                    ),
                    "review_status": record.review_status,
                    "verification_status": record.verification_status
                }
                for record in records
            ]
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve evidence records."
        )

    finally:
        db.close()


# --------------------------------------------------
# 2. EXTRACT RAW TEXT FROM A PDF
# --------------------------------------------------

@router.get("/{evidence_id}/extract")
def extract_evidence_pdf(evidence_id: str):
    db = SessionLocal()

    try:
        record = db.get(Evidence, evidence_id)

        if record is None:
            raise HTTPException(
                status_code=404,
                detail="Evidence record not found."
            )

        if record.file_type != "application/pdf":
            raise HTTPException(
                status_code=400,
                detail="This endpoint supports PDF files only."
            )

        with local_or_remote_evidence_file(
            record.stored_filename
        ) as pdf_path:

            result = extract_text_from_pdf(str(pdf_path))

        return {
            "evidence_id": record.id,
            "equipment_id": record.equipment_id,
            "technician_name": record.technician_name,
            "extraction": result
        }

    except HTTPException:
        raise

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="PDF file not found."
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except RuntimeError:
        raise HTTPException(
            status_code=502,
            detail="Could not retrieve PDF from cloud storage."
        )

    except SQLAlchemyError:
        raise HTTPException(
            status_code=500,
            detail="Database error while retrieving evidence."
        )

    finally:
        db.close()


# --------------------------------------------------
# 3. EXTRACT STRUCTURED INSPECTION DATA
# --------------------------------------------------

@router.get("/{evidence_id}/structured-extract")
def extract_structured_evidence(evidence_id: str):
    db = SessionLocal()

    try:
        record = db.get(Evidence, evidence_id)

        if record is None:
            raise HTTPException(
                status_code=404,
                detail="Evidence record not found."
            )

        if record.file_type != "application/pdf":
            raise HTTPException(
                status_code=400,
                detail="This endpoint supports PDF files only."
            )

        with local_or_remote_evidence_file(
            record.stored_filename
        ) as pdf_path:

            extraction = extract_text_from_pdf(str(pdf_path))

        structured_data = extract_structured_inspection_data(
            extraction["full_text"]
        )

        return {
            "evidence_id": record.id,
            "original_filename": record.original_filename,
            "structured_extraction": structured_data
        }

    except HTTPException:
        raise

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="PDF file not found."
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except RuntimeError:
        raise HTTPException(
            status_code=502,
            detail="Could not retrieve PDF from cloud storage."
        )

    except SQLAlchemyError:
        raise HTTPException(
            status_code=500,
            detail="Database error while retrieving evidence."
        )

    finally:
        db.close()


# --------------------------------------------------
# 4. AI IMAGE ANALYSIS USING GEMINI
# --------------------------------------------------

@router.post("/{evidence_id}/analyze-image")
def analyze_evidence_image(evidence_id: str):
    db = SessionLocal()

    try:
        record = db.get(Evidence, evidence_id)

        if record is None:
            raise HTTPException(
                status_code=404,
                detail="Evidence record not found."
            )

        supported_types = [
            "image/jpeg",
            "image/png",
            "image/webp"
        ]

        if record.file_type not in supported_types:
            raise HTTPException(
                status_code=400,
                detail="This endpoint supports image files only."
            )

        with local_or_remote_evidence_file(
            record.stored_filename
        ) as image_path:

            result = analyze_solar_panel_image(str(image_path))

        record.ai_analysis = result["analysis"]
        record.ai_provider = result["provider"]
        record.ai_model = result["model"]
        record.review_status = "pending_human_review"

        db.commit()
        db.refresh(record)

        return {
            "evidence_id": record.id,
            "equipment_id": record.equipment_id,
            "technician_name": record.technician_name,
            "original_filename": record.original_filename,
            "ai_analysis": result,
            "review_status": record.review_status,
            "saved_to_database": True
        }

    except HTTPException:
        db.rollback()
        raise

    except (FileNotFoundError, ValueError) as error:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except RuntimeError:
        db.rollback()
        raise HTTPException(
            status_code=502,
            detail="Could not retrieve image from cloud storage."
        )

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not save AI analysis to the database."
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=502,
            detail="AI image analysis failed. Please try again later."
        )

    finally:
        db.close()


# --------------------------------------------------
# 5. RETRIEVE SAVED AI IMAGE ANALYSIS
# --------------------------------------------------

@router.get("/{evidence_id}/ai-analysis")
def get_saved_ai_analysis(evidence_id: str):
    db = SessionLocal()

    try:
        record = db.get(Evidence, evidence_id)

        if record is None:
            raise HTTPException(
                status_code=404,
                detail="Evidence record not found."
            )

        if not record.ai_analysis:
            raise HTTPException(
                status_code=404,
                detail="No AI analysis is available for this evidence."
            )

        return {
            "evidence_id": record.id,
            "equipment_id": record.equipment_id,
            "technician_name": record.technician_name,
            "original_filename": record.original_filename,
            "ai_analysis": record.ai_analysis,
            "ai_provider": record.ai_provider,
            "ai_model": record.ai_model,
            "review_status": record.review_status
        }

    except HTTPException:
        raise

    except SQLAlchemyError:
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve saved AI analysis."
        )

    finally:
        db.close()


# --------------------------------------------------
# 6. GENERATE AND SAVE REQUIREMENT VERIFICATION
# --------------------------------------------------

@router.post("/{evidence_id}/verify-requirements")
def verify_evidence_requirements(evidence_id: str):
    db = SessionLocal()

    try:
        record = db.get(Evidence, evidence_id)

        if record is None:
            raise HTTPException(
                status_code=404,
                detail="Evidence record not found."
            )

        if not record.ai_analysis:
            raise HTTPException(
                status_code=400,
                detail="Run image analysis before requirement verification."
            )

        requirements = get_inspection_requirements()

        if not requirements:
            raise HTTPException(
                status_code=400,
                detail="No inspection requirements are configured."
            )

        result = verify_evidence_against_requirements(
            evidence_id=record.id,
            original_filename=record.original_filename,
            ai_analysis=record.ai_analysis,
            requirements=requirements
        )

        record.verification_report = result["report"]
        record.verification_provider = result["provider"]
        record.verification_model = result["model"]
        record.verification_status = "completed"

        db.commit()
        db.refresh(record)

        return {
            "evidence_id": record.id,
            "equipment_id": record.equipment_id,
            "verification_report": record.verification_report,
            "verification_provider": record.verification_provider,
            "verification_model": record.verification_model,
            "verification_status": record.verification_status,
            "human_review_required": True,
            "saved_to_database": True
        }

    except HTTPException:
        db.rollback()
        raise

    except ValueError as error:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not save the verification report."
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=502,
            detail="AI requirement verification failed."
        )

    finally:
        db.close()


# --------------------------------------------------
# 7. RETRIEVE SAVED REQUIREMENT VERIFICATION
# --------------------------------------------------

@router.get("/{evidence_id}/verification-report")
def get_verification_report(evidence_id: str):
    db = SessionLocal()

    try:
        record = db.get(Evidence, evidence_id)

        if record is None:
            raise HTTPException(
                status_code=404,
                detail="Evidence record not found."
            )

        if not record.verification_report:
            raise HTTPException(
                status_code=404,
                detail="No verification report is available."
            )

        return {
            "evidence_id": record.id,
            "equipment_id": record.equipment_id,
            "verification_report": record.verification_report,
            "verification_provider": record.verification_provider,
            "verification_model": record.verification_model,
            "verification_status": record.verification_status,
            "human_review_required": True
        }

    except HTTPException:
        raise

    except SQLAlchemyError:
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve verification report."
        )

    finally:
        db.close()


# --------------------------------------------------
# 8. SUBMIT FINAL MANAGER REVIEW
# --------------------------------------------------

@router.post("/{evidence_id}/review")
def submit_manager_review(evidence_id: str, payload: dict):
    from pydantic import ValidationError
    from app.models.review_decision import ReviewDecision
    from app.schemas.review import ReviewRequest

    db = SessionLocal()

    try:
        try:
            review = ReviewRequest.model_validate(payload)

        except ValidationError as error:
            raise HTTPException(
                status_code=422,
                detail=error.errors()
            )

        evidence = db.get(Evidence, evidence_id)

        if evidence is None:
            raise HTTPException(
                status_code=404,
                detail="Evidence record not found."
            )

        if evidence.verification_status != "completed":
            raise HTTPException(
                status_code=400,
                detail="Complete AI requirement verification before manager review."
            )

        if not evidence.verification_report:
            raise HTTPException(
                status_code=400,
                detail="No verification report is available for this evidence."
            )

        if review.decision == "rejected" and not review.reason:
            raise HTTPException(
                status_code=422,
                detail="A reason is required when rejecting a report."
            )

        existing_decision = db.scalar(
            select(ReviewDecision).where(
                ReviewDecision.evidence_id == evidence_id
            )
        )

        if existing_decision:
            raise HTTPException(
                status_code=409,
                detail="A manager decision has already been recorded for this evidence."
            )

        decision_record = ReviewDecision(
            evidence_id=evidence_id,
            reviewer_name=review.reviewer_name,
            decision=review.decision,
            reason=review.reason
        )

        evidence.review_status = review.decision

        db.add(decision_record)
        db.commit()
        db.refresh(decision_record)

        return {
            "evidence_id": decision_record.evidence_id,
            "reviewer_name": decision_record.reviewer_name,
            "decision": decision_record.decision,
            "reason": decision_record.reason,
            "created_at": decision_record.created_at
        }

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A manager decision already exists for this evidence."
        )

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not save the manager decision."
        )

    finally:
        db.close()


# --------------------------------------------------
# 9. RETRIEVE SAVED MANAGER REVIEW
# --------------------------------------------------

@router.get("/{evidence_id}/review-decision")
def get_manager_review_decision(evidence_id: str):
    from app.models.review_decision import ReviewDecision

    db = SessionLocal()

    try:
        evidence = db.get(Evidence, evidence_id)

        if evidence is None:
            raise HTTPException(
                status_code=404,
                detail="Evidence record not found."
            )

        decision = db.scalar(
            select(ReviewDecision).where(
                ReviewDecision.evidence_id == evidence_id
            )
        )

        if decision is None:
            raise HTTPException(
                status_code=404,
                detail="No manager decision has been recorded."
            )

        return {
            "evidence_id": decision.evidence_id,
            "reviewer_name": decision.reviewer_name,
            "decision": decision.decision,
            "reason": decision.reason,
            "created_at": decision.created_at
        }

    except HTTPException:
        raise

    except SQLAlchemyError:
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve manager decision."
        )

    finally:
        db.close()
