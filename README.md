# Medico — Clinical Care & Triage Workspace

Medico is an end-to-end full-stack clinical operations platform uniting electronic health records (EHR), deterministic ESI-5 symptom triage, conflict-checked appointment scheduling, live prescription drug-interaction screening, and a tamper-evident SHA-256 hash-chained audit ledger.

## Stack

- **Backend (`backend/`)**: Python 3.12, FastAPI, Pydantic v2, SQLite (WAL mode), stdlib PBKDF2-SHA256 + HS256 JWT auth, pytest.
- **Frontend (`frontend/`)**: React 18, TypeScript (strict), Vite, Lucide icons, custom editorial clinical CSS design system.

## Key Features

- **Role-Based Access Control (RBAC)**: `admin`, `doctor`, `nurse`, and `patient` roles with constant-time PBKDF2 password verification and signed JWT sessions.
- **Patient EHR Charts**: Searchable directory, demographics, allergies, chronic/active conditions, longitudinal vitals logging with accessible SVG sparklines, and SOAP/progress notes.
- **Deterministic ESI-5 Triage Engine**: Evaluates vitals and red-flag symptoms to assign acuity levels 1–5 with target wait times and transparent clinical rationale.
- **Conflict-Checked Scheduling**: Rejects overlapping provider intervals (`409 Conflict`) and enforces valid appointment status state-machine transitions.
- **Prescription Safety Checker**: Screens candidate medications against documented allergies (including penicillin, sulfa, NSAID, statin, and fluoroquinolone cross-reactivity) and pairwise drug interactions before issuing.
- **Tamper-Evident Audit Ledger**: Every clinical event appends a SHA-256 hash-chained row verifiable via `/api/audit/verify` and exportable to formula-safe CSV.

## Quick Start

### Backend API

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt pytest httpx
pytest -v
uvicorn app.main:app --reload --port 8000
```

API docs are served at `http://localhost:8000/docs`.

### Frontend UI

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Demo credentials (password `medico123`):

| Role | Email |
|---|---|
| Doctor | `dr.sharma@medico.local` |
| Admin | `admin@medico.local` |
| Nurse | `nurse.meera@medico.local` |
| Patient | `patient@medico.local` |

## Testing & Verification

- Backend: `cd backend && pytest -v` (20 unit and integration tests covering auth, RBAC, EHR, scheduling conflicts, ESI triage, drug interactions, CSV formula neutralization, and audit chain tamper detection).
- Frontend: `cd frontend && npm run build` (strict TypeScript typecheck + Vite production bundle).

## Security Notes

Set a strong random `MEDICO_SECRET_KEY` and `MEDICO_ENV=production` before deploying. In production mode, self-registration is locked to the `patient` role. This prototype is intended for educational and demonstration workflows and does not claim HIPAA/SOC2 certification.