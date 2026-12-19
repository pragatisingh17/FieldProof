# FieldProof Public Home Lab Report

**Report date:** 19 December 2026  
**Lab type:** Windows workstation plus hosted database, storage, AI, and API services  
**Classification:** Public. Secrets, connection strings, and private filenames are omitted.

The interactive version of this report is published at `/lab-report` on the FieldProof API.

## 1. Executive summary

FieldProof is a multimodal AI field-work verification platform. This home lab was used to build and check a demonstration workflow for solar inspection evidence: upload a file, extract document or image information, retrieve procedure text, assess requirements, and leave the final decision with a human manager.

| Check | Result |
|---|---|
| Automated tests | 56 passed |
| Average Recall@5 | 1.00 |
| Average Precision@5 | 0.267 |
| Mean Reciprocal Rank | 0.667 |
| Knowledge chunks | 19 |
| Public API health | Healthy |

FieldProof evaluates submitted evidence. It does not independently confirm physical work completion or equipment safety. A human inspection manager makes the final review decision.

## 2. Lab objective and scope

The demonstration scenario uses solar-panel inspections for a fictional company, SunGrid Energy.

In scope:

- PDF and image evidence uploads
- Private cloud storage and PostgreSQL metadata
- PDF text extraction and OCR
- Gemini image analysis
- Hybrid retrieval with BM25, vector search, and Reciprocal Rank Fusion
- Requirement-level verification with citations
- Human manager review

Out of scope for this report:

- Production authentication and authorization
- Official engineering or electrical safety certification
- Load testing, disaster-recovery drills, and penetration testing

## 3. Home lab environment

| Layer | Lab component | Role |
|---|---|---|
| Workstation | Windows 11 Home | Local development, tests, and report generation |
| Backend runtime | Python 3.12.7 | FastAPI application and RAG services |
| Frontend runtime | Node.js 26.14.0, React, TypeScript, Vite | Inspection dashboard |
| OCR | Tesseract 5.5.3 | Scanned document text recovery |
| Database | Supabase PostgreSQL with pgvector | Evidence, reviews, 768-dimension embeddings |
| Object storage | Private Supabase Storage bucket | Uploaded evidence files |
| Generative AI | Google Gemini, gemini-embedding-001 | Analysis, grounded answers, embeddings |
| Public backend | Render Docker service | Hosted FastAPI API |
| Source | GitHub FieldProof repository | Versioned application code |

## 4. Architecture

Technician or inspection manager → React dashboard → FastAPI backend → Supabase database and storage, Gemini, and RAG services → verification report → human manager review.

Upload validation covers file type, a 10 MB size limit, PDF page count, and image dimensions. If metadata cannot be saved after a cloud upload, the API attempts to delete the stored object.

## 5. Inspection requirements

| ID | Requirement |
|---|---|
| SOLAR-REQ-001 | Solar panel surface condition |
| SOLAR-REQ-002 | Vegetation and shading |
| SOLAR-REQ-003 | Mounting structure condition |
| SOLAR-REQ-004 | Electrical connection documentation |
| SOLAR-REQ-005 | Inspection site coverage |

Verification statuses: supported, missing, unclear, contradictory, not applicable.

## 6. Knowledge base

The retrieval corpus contains 19 chunks: 6 each from the surface, vegetation, and mounting procedures, plus 1 OCR chunk from a one-page scanned manual. Chunk size is 900 characters with 150 characters of overlap.

## 7. Automated tests

On 19 December 2026 the lab ran the FieldProof pytest suite. Result: **56 passed** in 16.45 seconds.

Covered areas include verification validation, RAG evaluation helpers, pipeline guards, answer generation, hybrid search, semantic retrieval, vector storage, embeddings, chunking, and PDF manual loading.

## 8. Retrieval evaluation

The three-case evaluation was re-run on 19 December 2026 with `top_k = 5`.

| Case | Precision@5 | Recall@5 | Reciprocal rank |
|---|---|---|---|
| solar_surface_evidence | 0.20 | 1.00 | 0.50 |
| vegetation_inspection | 0.40 | 1.00 | 0.50 |
| mounting_structure | 0.20 | 1.00 | 1.00 |
| **Average** | **0.267** | **1.000** | **0.667** |

Recall is complete for this small labelled set. Precision@5 is lower because each query has only one or two expected chunks.

## 9. Live service checks

Checked on 19 December 2026:

- `GET /health` returned HTTP 200 and `healthy`
- `GET /` returned HTTP 200
- `GET /docs` returned HTTP 200
- The demonstration evidence inventory contained 10 records: 8 PNG, 1 JPEG, 1 PDF
- Verification: 6 completed, 4 not verified
- Review: 2 approved, 2 rejected, 3 pending human review, 3 not analyzed

Public backend health: https://fieldproof-lgh4.onrender.com/health  
Source: https://github.com/pragatisingh17/FieldProof

The hosted demo currently has no application login. Use synthetic or authorized sample files only.

## 10. Security and publication controls

- Keep credentials in server-side environment variables.
- Keep the storage bucket private.
- Do not expose the storage service-role key in frontend code.
- Treat AI analysis as decision support.
- Require human review before accepting or rejecting evidence.
- This public report omits secrets, local account names, and original evidence filenames.

## 11. Limitations

- No comprehensive authentication or authorization yet
- Small retrieval corpus
- Photographs cannot prove electrical performance, hidden damage, or structural safety
- Monitoring, rate limiting, backups, and a production security review are still required

## 12. Reproduce

1. Install backend dependencies from `requirements.txt`.
2. Configure `.env` from `.env.example`.
3. Start the API with `python -m uvicorn app.main:app --reload`.
4. Start the dashboard from `frontend` with `npm run dev`.
5. Run `python -m pytest tests -q`.
6. Run `python -m app.services.rag.run_rag_evaluation`.
7. Open `/lab-report` on the API host.
