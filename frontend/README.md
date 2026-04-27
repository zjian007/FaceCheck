# FaceCheck — Frontend

Vite + React 18 + TypeScript + TailwindCSS. Built in **Week 2-3** of the
capstone timeline; this is the live, working app, not a placeholder.

## Stack

- **Vite 5** for dev server + build
- **React 18** + **TypeScript 5** in strict mode
- **TailwindCSS 3** for styling (utility-first, no design system)
- **react-router-dom 6** for `/` (Capture) and `/history`
- **chart.js** + **react-chartjs-2** for the trend dashboard
- Plain `fetch` for API calls (no axios — keeps the bundle lean)

## Talking to the backend

Two ways:

1. **Dev proxy (recommended).** `vite.config.ts` proxies `/api/*` to
   `http://127.0.0.1:8000`, so the React code calls relative paths like
   `fetch("/api/health")` and CORS never enters the picture.
2. **Explicit base URL.** Set `VITE_API_BASE_URL=https://your-backend.example.com`
   in `.env.local` to point at a deployed backend.

## Run

```bash
cd frontend
npm install        # one-time
npm run dev        # http://localhost:5173

# In another terminal, run the FastAPI backend:
cd ../backend
uvicorn app.main:app --reload   # http://127.0.0.1:8000
```

## Scripts

| Command            | What it does                              |
|--------------------|-------------------------------------------|
| `npm run dev`      | Vite dev server with HMR                  |
| `npm run build`    | `tsc -b` typecheck + production build     |
| `npm run preview`  | Preview the production build locally      |
| `npm run typecheck`| Type check only, no build                 |

## Source layout

```
frontend/src/
├── main.tsx                  # Entry — mounts <App/> with BrowserRouter
├── App.tsx                   # Layout shell + routes
├── index.css                 # Tailwind base + reusable component classes
├── lib/
│   ├── types.ts              # TS mirror of backend Pydantic models
│   └── api.ts                # Typed fetch wrapper (analyze/history/health)
└── components/
    ├── Capture.tsx           # Take or upload a selfie
    ├── Result.tsx            # Render Analysis + Alert
    └── History.tsx           # Trend line chart + table
```
