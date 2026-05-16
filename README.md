# FaceCheck

**An AI-Powered Daily Facial Biomarker Health Alert System**

CSC 675 Capstone in AI · DePaul University · Spring 2026
Author: Zhenxing Jian (zjian@depaul.edu) · Individual project

---

## TL;DR

Take one selfie a day → Claude Vision API analyzes facial health signals (eye redness, eye bags, pallor, sunken cheeks, skin texture) → return a Health Risk Score (1–10) with reasoning and prioritized recommendations → an agentic layer tracks trends over time and proactively alerts when risk thresholds are crossed.

Inspired by the 2025 sudden cardiac death of Chinese online educator Zhang Xuefeng, where retrospective review of his last live stream showed clear visible warning signals hours before the event.

---

## Research Question

> Can a vision-based LLM reliably and consistently detect meaningful health-related facial signals from daily selfie photos without any specialized medical imaging equipment?

---

## System Architecture

Three-layer agentic system:

1. **Input Layer** — Web UI captures or uploads a selfie. Image is resized to 512px (aspect preserved) and base64-encoded.
2. **Analysis Layer (AI Agent)** — Image is sent to Claude Vision API with an engineered system prompt. The model returns structured JSON: `signals`, `score` (1–10), `reasoning`, `recommendations`.
3. **Agentic Memory Layer** — Each submission stored with timestamp + score. A trend detector watches a 7-day rolling average; if score > threshold (default 7) or 3-day trend is consistently rising, a proactive alert is generated.

Privacy: photos are analyzed in real time and **not** persistently stored. Only extracted scores and signal labels are kept.

---

## Tech Stack (Week 1)

See `docs/tech_stack.md` for full rationale.

| Layer | Choice |
|------|------|
| Frontend | React (Vite) + TailwindCSS + Chart.js |
| Backend | FastAPI (Python 3.11+) |
| AI | Anthropic Claude Vision API (Python SDK) |
| Storage | SQLite (file-local) |
| Hosting | Local dev for demo; Vercel-ready frontend later |

---

## Repository Layout

```
FaceCheck/
├── README.md
├── .gitignore
├── .env.example
├── docs/
│   ├── tech_stack.md           ← Week 1 deliverable
│   └── wireframes.md           ← Weeks 2-3 deliverable
├── backend/                    ← FastAPI app
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py             ← FastAPI entry
│   │   ├── api/routes.py       ← /analyze, /history, /health
│   │   ├── services/
│   │   │   ├── vision.py       ← Claude Vision wrapper
│   │   │   └── trend.py        ← Agentic memory / trend detection
│   │   ├── models/schemas.py   ← Pydantic request/response models
│   │   ├── db/database.py      ← SQLite setup
│   │   └── prompts/
│   │       └── facial_analyst.md ← System prompt (iterative)
│   ├── scripts/
│   │   └── seed_history.py     ← Dev seeder for the History chart
│   └── tests/
└── frontend/                   ← Vite + React + TS + Tailwind
    ├── package.json
    └── src/
```

---

## Evaluation Plan (from proposal)

| Dimension | Target |
|-----------|--------|
| Consistency (same photo × 3) | scores within ±1 point, ≥90% of the time |
| Health/unhealthy classification | ≥80% accuracy on 20-photo labeled test set |
| User satisfaction (Likert 1–5) | mean ≥3.5 from ≥5 testers |
| Baseline | beat naive "always-5" predictor |

---

## 9-Week Timeline

| Week | Activity | Deliverable |
|------|----------|-------------|
| 1 | Lit review, finalize tech stack, scaffold repo | Repo + tech stack doc |
| 2–3 | UI/UX wireframes, photo upload pipeline, Claude Vision integration | Working upload + API call prototype ← **we are here** |
| 4–5 | Prompt engineering, score generation, recommendation engine | Functional analysis module |
| 6–7 | History storage, trend detection, agentic alerts | Full agentic app |
| 8 | User testing (5–10 participants) | User testing report |
| 9 | Bug fixes, demo prep, final report | Final demo + report |

---

## Quick Start

You need two terminals — one for the FastAPI backend, one for the Vite frontend.

### 1. Backend (FastAPI · port 8000)

macOS / Linux:

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example ../.env       # then fill in ANTHROPIC_API_KEY
uvicorn app.main:app --reload --port 8000
```

Windows (cmd / PowerShell):

```cmd
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy ..\.env.example ..\.env
uvicorn app.main:app --reload --port 8000
```

Health check: `curl http://localhost:8000/health`
Interactive API docs: open `http://localhost:8000/docs`.

### 2. Frontend (Vite + React · port 5173)

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The Vite dev server proxies `/api/*` to `http://127.0.0.1:8000`, so as long as both processes are running, the app is fully wired.

> **Camera note:** clicking *Take selfie* uses `getUserMedia`, which requires a secure context. `localhost` counts as secure, so the dev server is fine. If you ever load the app over plain `http://` from another device on your LAN, the browser will refuse the camera and the UI silently falls back to the OS file picker.

### 3. (Optional) Seed dev history

The `daily_score` table stores **one row per calendar day** (latest selfie wins), so the History chart only has a single point until you have used the app for a while. To populate the chart immediately for development, run the seeder from `backend/`:

```cmd
cd backend
.venv\Scripts\activate            :: macOS/Linux: source .venv/bin/activate
python scripts\seed_history.py --days 30
```

The seeder is idempotent and supports three modes:

| Mode | Command | Behavior |
|------|---------|----------|
| **Fresh seed** | `python scripts/seed_history.py --days 30` | Inserts 30 synthetic days. On a clean DB this prints `Seeded 30 new days, overwrote 0, skipped 0`. |
| **Re-run (idempotent)** | same command again | Skips dates that already exist. Output: `Seeded 0 new days, overwrote 0, skipped 30 (already present)`. Safe to run any time — never overwrites real readings. |
| **Force overwrite** | `python scripts/seed_history.py --days 30 --force` | Replaces every row in the window with fresh synthetic values. Output: `Seeded 0 new days, overwrote 30, skipped 0`. Useful for resetting to a known fixture. |
| **Clear window** | `python scripts/seed_history.py --clear --days 30` | Removes seeded rows in the last 30 days but **preserves today's row** (so any real selfie you took today survives). Output: `Cleared N row(s) in window [...]. Today's row (...) was preserved.` |
| **Clear everything** | `python scripts/seed_history.py --clear --all` | Wipes the entire `daily_score` table, including today. Output: `Cleared N row(s). Table is now empty.` Use this for a full reset before a demo. |

The seed modes never touch today's row, so any real selfie you have already taken today is preserved. Use `--seed N` to vary the synthetic pattern (default `42`, fully reproducible). `--clear` is mutually exclusive with `--force`, and `--all` only takes effect alongside `--clear`.

### 4. Run backend tests

```cmd
cd backend
.venv\Scripts\activate
pytest -q
```

Expected: `13 passed`.

---

## Disclaimer

FaceCheck is a research prototype and **not a medical device**. It does not provide diagnosis. All output is informational only; consult a licensed physician for medical concerns.

_Last updated: 2026-04-27_
