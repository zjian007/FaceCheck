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
│   └── literature_review.md    ← Week 1 (next round)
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
│   └── tests/
└── frontend/                   ← Set up in Week 2–3
    └── README.md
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
| 1 | Lit review, finalize tech stack, scaffold repo | **Repo + tech stack doc** ← we are here |
| 2–3 | UI/UX wireframes, photo upload pipeline, Claude Vision integration | Working upload + API call prototype |
| 4–5 | Prompt engineering, score generation, recommendation engine | Functional analysis module |
| 6–7 | History storage, trend detection, agentic alerts | Full agentic app |
| 8 | User testing (5–10 participants) | User testing report |
| 9 | Bug fixes, demo prep, final report | Final demo + report |

---

## Quick Start (will work after backend scaffolding)

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example ../.env  # then fill in ANTHROPIC_API_KEY
uvicorn app.main:app --reload

# Health check
curl http://localhost:8000/health
```

---

## Disclaimer

FaceCheck is a research prototype and **not a medical device**. It does not provide diagnosis. All output is informational only; consult a licensed physician for medical concerns.

_Last updated: 2026-04-27_
