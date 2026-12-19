# FieldProof home lab notes

**Author:** Pragati Singh  
**Date:** 19 December 2026  
**Project:** FieldProof, a field-evidence review demo for solar inspections

I wrote these notes after running FieldProof on my Windows 11 machine and checking the hosted API. The point of the work was simple: a technician uploads a photo or PDF, the system reads what it can, compares that against the inspection notes I stored, and a manager still has to accept or reject the result.

FieldProof does not prove that the panels are safe or that the work was finished. It only reviews the files that were submitted.

The web version of these notes is at `/lab-report` on the API.

## What I was trying to show

The demo company is fictional. I called it SunGrid Energy so the sample reports had a name on them. I used solar panel photos and short PDF inspection sheets because that is a realistic field-work case: someone on site sends evidence, someone in the office has to decide if it is enough.

I kept the demo to one inspection type. Five checks sit in the catalogue:

- panel surface
- vegetation and shade
- mounting hardware
- electrical connections
- whether the photo actually covers the site

Each check can come back as supported, missing, unclear, contradictory, or not applicable.

I did not try to turn this into a production system. There is still no proper login, and I have not done load testing or a formal security review.

## Where I ran it

Most of the coding and testing happened on my laptop.

| Piece | What I used |
|---|---|
| Computer | Windows 11 Home |
| Backend | Python 3.12.7, FastAPI, Uvicorn |
| Dashboard | React, TypeScript, Vite, Node.js 26.14.0 |
| OCR | Tesseract 5.5.3 |
| Database | Supabase PostgreSQL with pgvector |
| Files | a private Supabase Storage bucket |
| Model calls | Google Gemini, including gemini-embedding-001 |
| Public API | Render, Docker |
| Code | GitHub, `pragatisingh17/FieldProof` |

Keys and connection strings stay in `.env` and in the host dashboards. I left them out of this public write-up on purpose.

## How a file moves through the app

I upload from the dashboard with a technician name and an equipment ID. The API rejects empty names, files over 10 MB, broken PDFs, and images that are not JPEG, PNG, or WEBP. A PDF also has to have between 1 and 100 pages.

If the file is accepted, it goes to private storage and the row goes into PostgreSQL. If the database write fails after the upload, the code tries to delete the stored file so I do not leave an orphan object.

For a PDF I can pull the text out. If the page is just a scan, Tesseract has to read it. For a photo, Gemini is asked only about what is visible on the panel. I do not let it claim electrical performance from a picture.

Before the requirement check, each of the five items searches the manuals on its own. Search is a mix of keyword matching and vector search. The answer has to cite chunks that were actually retrieved. If the model invents a citation, the report is rejected. After that, a manager can approve or reject.

The tables I care about are `evidence`, `review_decisions`, and `knowledge_chunks`. The original files stay in the private bucket.

## What the manuals actually contain

I wrote three short procedure notes: surface, vegetation, and mounting. I also added one scanned one-page sample manual. After chunking at 900 characters with 150 characters of overlap, I had 19 chunks. Eighteen came from the markdown notes. One came from the scan.

Embeddings are 768 numbers from `gemini-embedding-001`. Keyword search uses BM25 with the usual 1.5 and 0.75 settings. The two ranked lists are merged with Reciprocal Rank Fusion. I capped `top_k` at 5 so a query cannot pull the whole tiny corpus and call that retrieval.

## Tests I ran on 19 December

I ran the pytest suite from the project virtual environment. All 56 tests passed. The run took 16.45 seconds. The only noise was a deprecation warning from the PDF library import.

Those tests cover the verification rules, citation checks, retrieval helpers, answer generation, hybrid search, embeddings, chunking, and loading the PDF manual. A few of the search tests talk to the live database, so this was not only mocked logic.

I also ran the older sample scripts. The text PDF extracted cleanly. The structured parser picked up equipment ID `SOLAR-001`, technician `Test Technician`, and the line about dust on the panel surface.

## Retrieval scores, and why precision looks weak

I re-ran the three labelled questions with five results each.

| Question | Precision@5 | Recall@5 | Rank of first useful chunk |
|---|---|---|---|
| What evidence is needed for panel surfaces? | 0.20 | 1.00 | second |
| What should be checked for vegetation and shade? | 0.40 | 1.00 | second |
| What mounting problems should be inspected? | 0.20 | 1.00 | first |

Average precision was 0.267. Average recall was 1.000. Mean reciprocal rank was 0.667.

Recall looks perfect because the expected chunk did show up in the top five every time. Precision looks poor because I asked for five chunks and most questions only have one or two labelled answers. On a 19-chunk corpus that is expected. I would not quote 0.267 as a production retrieval score. I would say the right notes were found, and the ranking still puts a purpose paragraph ahead of the evidence paragraph on two of the three questions.

## What the public API showed

I called the Render service the same day.

- `/health` returned healthy
- `/` said the backend was running
- `/docs` opened
- the evidence list had 10 demo records: 8 PNG, 1 JPEG, 1 PDF
- 6 of those records had a completed verification, 4 did not
- review state was mixed: 2 approved, 2 rejected, 3 waiting for a manager, 3 not analysed yet

I am only publishing counts. The hosted list has no login, so this demo should stay on sample files.

Health check: https://fieldproof-lgh4.onrender.com/health  
Code: https://github.com/pragatisingh17/FieldProof

## What I would not trust yet

A photo cannot show micro-cracks, bolt torque, grounding, or hidden damage. The manuals say that, and the verifier is supposed to stay inside those limits.

The knowledge base is small. Three short notes and one scanned page are enough for a demo, not for a real inspection programme.

I still need login, rate limits, monitoring, and a backup restore I have actually tried. Until then this is a lab project.

## How to run the same checks

1. Make a Python 3.12 virtual environment and install `requirements.txt`.
2. Copy `.env.example` to `.env` and fill in the database, Gemini, and storage values.
3. Start the API with `python -m uvicorn app.main:app --reload`.
4. In `frontend`, run `npm install` and `npm run dev`.
5. Run `python -m pytest tests -q`.
6. Run `python -m app.services.rag.run_rag_evaluation`.
7. Open `/lab-report` if you want these notes in the browser.

Local docs are at `http://127.0.0.1:8000/docs`. The dashboard defaults to `http://localhost:5173`.
