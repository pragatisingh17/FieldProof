# FieldProof

### Multimodal AI Field-Work Verification Platform



FieldProof is an AI-assisted field inspection and evidence verification platform. It helps inspection teams collect evidence, extract information from documents and images, compare submitted evidence against documented procedures, and generate explainable reports for human review.



The demonstration scenario uses solar-panel inspections for a fictional company, SunGrid Energy.



> **Important:** FieldProof evaluates submitted evidence. It does not independently confirm physical work completion or equipment safety. A human inspection manager makes the final review decision.



## Features



- PDF and image evidence uploads (JPEG, PNG, WEBP).

- Private cloud evidence storage using Supabase Storage.

- PostgreSQL database integration.

- PDF text extraction and OCR for scanned documents.

- Image analysis using Google Gemini.

- Structured inspection information extraction.

- Retrieval-Augmented Generation (RAG).

- Hybrid retrieval using BM25 and vector search.

- Reciprocal Rank Fusion (RRF).

- Requirement-level verification with supporting citations.

- Missing, unclear, contradictory, and not-applicable evidence identification.

- Human manager review decisions.



## Technology Stack



| Component | Technology |

|---|---|

| Frontend | React, TypeScript, Vite |

| Backend | Python, FastAPI |

| Database | Supabase PostgreSQL |

| ORM and migrations | SQLAlchemy, Alembic |

| File storage | Supabase Storage |

| Generative AI | Google Gemini |

| Embeddings | Gemini Embedding |

| Vector database | pgvector |

| Keyword retrieval | BM25 |

| PDF extraction | PyMuPDF |

| OCR | Tesseract, pytesseract |

| Image processing | Pillow |

| Deployment | Vercel, Render |



## RAG Pipeline



1\. Load inspection procedure documents and PDF manuals.

2\. Extract text from manuals.

3\. Split documents into meaningful chunks.

4\. Generate embeddings.

5\. Store chunks and embeddings using pgvector.

6\. Retrieve the most relevant chunks.

7\. Combine BM25 and vector search using Reciprocal Rank Fusion.

8\. Generate grounded answers with citations.

9\. Handle insufficient context and unknown answers.

10\. Evaluate retrieval and answer quality.



## Inspection Requirements



The solar inspection demonstration covers:



- Surface condition

- Vegetation and shading

- Mounting condition

- Electrical connections

- Site coverage



Verification statuses include supported, missing, unclear, contradictory, and not applicable.



## Public Home Lab Report



A sanitized public report of the FieldProof home lab is available in:



- `docs/HOME_LAB_REPORT.md`

- `docs/home-lab-report/index.html`



After the backend is running, open:



- Local: http://127.0.0.1:8000/lab-report

- Hosted API: https://fieldproof-lgh4.onrender.com/lab-report



The hosted URL becomes available after the backend is redeployed with this report included.



## Architecture



Technician / Inspection Manager → React Frontend → FastAPI Backend → Supabase Database and Storage / Gemini AI / RAG Services → Verification Report → Human Manager Review.



## Project Structure



- `app/` — FastAPI backend, models, schemas, and services.

- `app/services/rag/` — RAG and verification services.

- `frontend/` — React and TypeScript dashboard.

- `alembic/` — Database migrations.

- `knowledge\_base/manuals/` — Inspection procedure manuals.

- `data/` — Extracted manuals and RAG artifacts.

- `scripts/` — Utility scripts.

- `tests/` — Automated tests.

- `requirements.txt` — Python dependencies.

- `Dockerfile` — Backend container configuration.

- `render.yaml` — Render deployment configuration.



## Run Locally



### Prerequisites



- Python 3.12

- Node.js and npm

- Supabase project

- Google Gemini API key

- Tesseract OCR for scanned-document processing



### Backend Setup



Create a virtual environment and install dependencies:



&#x20;   py -3.12 -m venv .venv

&#x20;   .\\.venv\\Scripts\\Activate.ps1

&#x20;   python -m pip install -r requirements.txt



Create a root `.env` file using `.env.example` as a template.



Required environment variables:



- `DATABASE\_URL`

- `GEMINI\_API\_KEY`

- `SUPABASE\_URL`

- `SUPABASE\_SERVICE\_ROLE\_KEY`

- `SUPABASE\_STORAGE\_BUCKET`

- `FRONTEND\_ORIGINS`



Start the backend from the project root:



&#x20;   python -m uvicorn app.main:app --reload



Backend: http://127.0.0.1:8000



API documentation: http://127.0.0.1:8000/docs



Health check: http://127.0.0.1:8000/health



### Frontend Setup



Open another terminal:



&#x20;   Set-Location "C:\\FIELD PROOF\\frontend"

&#x20;   npm install

&#x20;   npm run dev



Frontend: http://localhost:5173/



For deployment, configure `VITE\_API\_BASE\_URL` to the public backend URL.



## Database Migrations



FieldProof uses Alembic to manage database schema changes.



For a completely new database, inspect the migration history and apply the migrations after checking the database configuration.



&#x20;   python -m alembic heads

&#x20;   python -m alembic upgrade head



Do not blindly apply migrations to an existing database. Check its current schema and migration version first.



## Deployment



### Backend — Render



The project includes a Dockerfile and Render configuration.



Configure these environment variables in Render:



- `DATABASE\_URL`

- `GEMINI\_API\_KEY`

- `SUPABASE\_URL`

- `SUPABASE\_SERVICE\_ROLE\_KEY`

- `SUPABASE\_STORAGE\_BUCKET`

- `FRONTEND\_ORIGINS`



### Frontend — Vercel



Configure:



- Root directory: `frontend`

- Build command: `npm run build`

- Output directory: `dist`

- Environment variable: `VITE\_API\_BASE\_URL`, set to the deployed backend URL.



Ensure backend CORS allows the deployed frontend origin.



## Security and Responsible Use



- Keep credentials in server-side environment variables.

- Keep the Supabase Storage bucket private.

- Never expose the Supabase service-role key in frontend code.

- Use synthetic or appropriately authorized demonstration data.

- Treat AI analysis as decision support, not a substitute for inspection.

- Require human review before accepting or rejecting evidence.



## Current Project Scope



The core demonstration workflows for evidence upload, cloud storage, document and image processing, RAG retrieval, requirement verification, and manager review have been implemented and tested locally.



Further work is required before production use, including comprehensive authentication and authorization, security review, monitoring, backup and recovery, rate limiting, and deployment-level testing.



## License



Add a license before distributing or reusing this project publicly.
