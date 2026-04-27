# FaceCheck — Tech Stack

**Document type:** Week 1 deliverable
**Author:** Zhenxing Jian
**Last updated:** 2026-04-27
**Course:** CSC 675 Capstone in AI · DePaul University

---

## 1. Architecture at a glance

```
┌────────────────┐     HTTPS / multipart       ┌──────────────────────────┐
│  React (Vite)  │  ─────────────────────────▶ │  FastAPI (Python 3.11)   │
│  TailwindCSS   │                             │  ┌────────────────────┐  │
│  Chart.js      │  ◀─────────────────────────  │  │ /analyze /history │  │
└────────────────┘     JSON                    │  │ /health            │  │
                                               │  └────────────────────┘  │
                                               │           │              │
                                               │     ┌─────▼──────┐       │
                                               │     │  services  │       │
                                               │     │  vision.py │ ──┐   │
                                               │     │  trend.py  │   │   │
                                               │     └────────────┘   │   │
                                               │           │          │   │
                                               │      ┌────▼────┐     │   │
                                               │      │ SQLite  │     │   │
                                               │      │  .db    │     │   │
                                               │      └─────────┘     │   │
                                               └──────────────────────┼───┘
                                                                      │
                                                                      ▼
                                                          ┌────────────────────┐
                                                          │ Anthropic Messages │
                                                          │  Claude Vision API │
                                                          └────────────────────┘
```

Three logical layers, mapped onto the proposal:

| Proposal layer | Implementation |
|----------------|----------------|
| Input Layer | React frontend + FastAPI `/analyze` multipart endpoint |
| Analysis Layer (AI Agent) | `services/vision.py` → Anthropic Messages API with system prompt + structured JSON |
| Agentic Memory Layer | SQLite (`daily_score` table) + `services/trend.py` rules |

---

## 2. Component-by-component selection

### 2.1 Frontend — React + Vite + TypeScript

**Choice:** React 18 with Vite, TypeScript, TailwindCSS, Chart.js.

**Why:**
- Vite gives ~instant HMR, which matters because we'll iterate prompt → response → UI a lot.
- TypeScript catches schema drift between backend Pydantic models and frontend code early.
- Tailwind keeps styling out of our way for a one-quarter project; we don't need a design system.
- Chart.js has the simplest API for the single line chart (history dashboard) and is in the proposal.

**Alternatives considered:**
- *Next.js* — overkill for a single-page demo, adds SSR complexity we don't need.
- *Plain HTML + vanilla JS* — would slow down state management once we add history view.

### 2.2 Backend — FastAPI (Python)

**Choice:** FastAPI on Python 3.11+, served by `uvicorn`.

**Why:**
- The Anthropic Python SDK is the most mature client; the team has the most prompt-engineering tooling in Python (notebook iteration, image preprocessing via Pillow).
- FastAPI's Pydantic-driven schemas double as the contract for Claude's structured JSON output — define once, validate everywhere.
- Auto-generated OpenAPI docs at `/docs` are useful for the demo and for the grader.

**Alternatives considered:**
- *Node.js (Express/Fastify)* — same-language stack with the frontend, simpler Vercel deploy. Rejected because Python wins on AI iteration speed; this project is more model-bound than serving-bound.
- *Flask* — works, but lacks first-class async + Pydantic, which we want for the API contract.

### 2.3 AI — Anthropic Claude Vision

**Choice:** `anthropic` Python SDK, default model `claude-sonnet-4-6`.

**Why:**
- Vision-capable, reliable structured-JSON output, good at calibrated severity language.
- Single-model, single-vendor — fewer moving parts for a one-person capstone.

**Model version note:** the proposal originally referenced `claude-sonnet-4-20250514`. As of 2026-04-27, the current production Sonnet is `claude-sonnet-4-6`, which is what `.env.example` defaults to. The model is configurable via the `CLAUDE_MODEL` env var, so we can pin to the proposal version for reproducibility runs if a grader requests it.

**Token / cost shape:**
- One image (≈512px) ≈ a few hundred input tokens.
- Output capped at `CLAUDE_MAX_TOKENS=1024` — enough for a JSON payload with 5–10 signals.
- At default Sonnet pricing, a single submission is well under $0.05; full quarter of testing fits comfortably in a student API budget.

**Alternatives / fallback (already in proposal §3 Backup Plans):**
- GPT-4o Vision — same JSON pattern, different SDK. Would only require swapping `services/vision.py`.

### 2.4 Storage — SQLite

**Choice:** SQLite via Python stdlib (`sqlite3`), one table: `daily_score`.

**Schema:**
```sql
CREATE TABLE daily_score (
  on_date    TEXT PRIMARY KEY,   -- 'YYYY-MM-DD'
  score      REAL NOT NULL,
  signals    TEXT NOT NULL,       -- JSON array of labels
  created_at TEXT NOT NULL
);
```

**Why:**
- Zero infrastructure: a single file in `backend/data/facecheck.db`.
- Matches the privacy story in the proposal — photos are *not* stored; only scores and signal labels are.
- `sqlite3` is stdlib, so no SQLAlchemy/Alembic ceremony for an MVP with one table.

**Alternatives considered:**
- *Firebase Firestore* — would add cloud auth + multi-device sync, but pulls in Google project setup and puts user-derived metadata in someone else's cloud. Rejected for Week 1; can wrap behind a repository interface later if needed.
- *PostgreSQL* — overkill; we don't need concurrent writers.

### 2.5 Image preprocessing — Pillow

**Choice:** `Pillow` to resize to 512px (longest side, aspect preserved) before base64 encoding.

**Why:** keeps payload predictable, reduces token cost, and matches the proposal's stated preprocessing.

### 2.6 Configuration — pydantic-settings + .env

All knobs (API keys, thresholds, model name, CORS origins) live in `.env`. The `Settings` object in `app/config.py` is the single source of truth. `.env.example` is the template that gets committed.

### 2.7 Testing — pytest

`pytest` + `fastapi.testclient.TestClient`. Week 1 ships smoke tests:
- `/`, `/health` return 200
- `detect_trend()` correctly identifies threshold and rising-streak alerts

The full evaluation harness (consistency / accuracy / Likert) is built in Week 8.

---

## 3. Repo layout (post-Week-1)

```
FaceCheck/
├── README.md
├── .gitignore
├── .env.example
├── docs/
│   ├── tech_stack.md            ← THIS FILE
│   └── literature_review.md     ← drafted next round
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py              FastAPI entry, CORS, lifespan, router include
│   │   ├── config.py            pydantic-settings, reads ../.env
│   │   ├── api/routes.py        /health, /analyze, /history
│   │   ├── services/
│   │   │   ├── vision.py        Claude Vision wrapper (Week 1: stub)
│   │   │   └── trend.py         Threshold + rising-streak detection
│   │   ├── models/schemas.py    Pydantic models = Claude JSON contract
│   │   ├── db/database.py       sqlite3 connect / init / insert / query
│   │   └── prompts/
│   │       └── facial_analyst.md  System prompt v0.1
│   └── tests/
│       └── test_smoke.py
└── frontend/
    └── README.md                Placeholder; bootstrapped in Week 2
```

---

## 4. Local dev workflow

```bash
# One-time
git init
git add .
git commit -m "Week 1: project skeleton + tech stack doc"

# Backend
cd backend
python -m venv .venv
# Windows:    .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

# Configure
cp ../.env.example ../.env   # edit ANTHROPIC_API_KEY

# Run
uvicorn app.main:app --reload
# OpenAPI docs: http://localhost:8000/docs
# Smoke tests: pytest -q
```

---

## 5. Open decisions deferred to later weeks

| Decision | When |
|----------|------|
| Final prompt wording + few-shot examples | Week 4 (after collecting calibration set) |
| Whether to keep stub vs. add a real-API switch in CI | Week 5 |
| User auth model (anonymous, magic-link, or none) | Week 6, only if multi-user testing requires it |
| Deployment target for demo (local laptop vs. Vercel + Render) | Week 9 |

---

## 6. Risks tracked from proposal §3

| Risk | Mitigation in current stack |
|------|-----------------------------|
| Claude API rate limit / outage | `services/vision.py` is the single integration point; swap to GPT-4o Vision in <30 LOC. |
| Web app scope creep | Backend is fully usable via `/docs` Swagger UI; if frontend slips, we can demo from Swagger. |
| User recruitment fails | Public datasets (AffectNet / RaFD) drop into `backend/tests/fixtures/` without changing the API. |

---

_Tech stack frozen for Week 1. Any changes require updating this doc and noting the date._
