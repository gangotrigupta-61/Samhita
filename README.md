# SAMHITA

AI-powered **Clinical Data Normalization & Hospital Insurance Claims Lifecycle** platform.  
SAMHITA transforms unstructured hospital documents (discharge summaries, lab reports, prescriptions, and bills) into structured, coded, FHIR R4-compliant clinical data and manages insurance claims from pre-authorization to closure.

---

## Key Features

- **Document Ingestion & Vision OCR**: Upload PDFs, scanned images (`PNG`, `JPG`), or raw clinical text; multi-page PDFs are converted and parsed via Google Gemini Vision.
- **Clinical NLP & Medical Coding**: Extracts diagnoses, procedures, medications, labs, vitals, and demographics with abbreviation expansion and negation detection, then maps entities to **ICD-10**, **CPT**, and **LOINC** using local FAISS vector indexes.
- **Interoperability & Compliance Exports**: Generates **FHIR R4** bundles, **Ayushman PMJAY** claim payloads, CSV entity exports, and downloadable PDF summaries.
- **Billing Reconciliation & Severity Alerts**: Flags clinical-to-billing discrepancies and critical vitals/diagnoses for review.
- **11-Stage Claims Lifecycle**: Tracks patient cases across `PreAuth`, `Submission`, `QueryHandling`, `Approval`, `Admission`, `BillGeneration`, `Enhancement`, `Discharge`, `Settlement`, `Reconciliation`, and `Closure` with approval probability estimates.
- **Human-in-the-Loop Review**: Dedicated verification queue to approve or correct extracted clinical entities and codes.
- **Clinical AI Chat & Voice Assistant**: Patient-scoped Q&A chatbot and voice assistant with multilingual STT/TTS support.

---

## Tech Stack

- **Backend (`samhita-backend/`)**: Python, FastAPI, SQLAlchemy (Supabase PostgreSQL with automatic local SQLite fallback), PyMuPDF, FAISS, `sentence-transformers`, Google GenAI, Groq, Sarvam AI, LiveKit.
- **Frontend (`samhita-ui/`)**: Next.js 16, React 19, TypeScript, Tailwind CSS v4, shadcn/Base UI, Framer Motion, Recharts.

---

## Project Structure

```text
SAMHITA/
├── samhita-backend/        # FastAPI API, AI pipeline, FAISS indexes, SQLAlchemy models
│   ├── main.py             # FastAPI app entry point
│   ├── models/             # Database models & PostgreSQL/SQLite connection
│   ├── routers/            # Upload, documents, cases, claims, review, export, chat, voice
│   ├── services/           # Vision, NLP, FAISS mapper, FHIR builder, reconciler, PDF, voice
│   └── data/               # Pre-built FAISS indexes & reference medical codes
└── samhita-ui/             # Next.js 16 frontend application
    └── src/
        ├── app/            # Landing, login, dashboard, upload, review, alerts, analytics, chat, voice
        ├── components/     # Shared UI and clinical workflow components
        └── lib/            # API client, auth context, Supabase realtime helpers
```

---

## Getting Started

### Prerequisites

- **Python** 3.9+
- **Node.js** 18+

### 1. Configure Environment Variables

Copy `samhita-backend/.env.example` to `samhita-backend/.env` and add your API keys:

```env
GEMINI_API_KEY=your_gemini_api_key
GROQ_API_KEY=your_groq_api_key
DATABASE_URL=your_postgres_connection_string   # Optional: falls back to local SQLite if omitted/unreachable
SARVAM_API_KEY=your_sarvam_api_key             # Optional: falls back to Groq Whisper STT + browser TTS
```

*(Optional)* For Supabase Realtime updates on the frontend, create `samhita-ui/.env.local` with `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY`. To point the UI at a non-local API, set `NEXT_PUBLIC_API_URL` (defaults to `http://localhost:8000`).

### 2. Run the Backend

```bash
cd samhita-backend
pip install -r requirements.txt
python seed_demo.py        # Optional: populate sample patients, cases, and alerts
python -m uvicorn main:app --reload --port 8000
```

- API Health: `http://localhost:8000/health`
- Swagger Docs: `http://localhost:8000/docs`

### 3. Run the Frontend

Open a new terminal:

```bash
cd samhita-ui
npm install
npm run dev
```

Open `http://localhost:3000` in your browser.

### 4. Demo Accounts

Sign in at `http://localhost:3000/login`:

- **Doctor Workspace**: `doctor@hospital.org` / `doctor123`
- **Billing / Admin Workspace**: `admin@hospital.org` / `admin123`
