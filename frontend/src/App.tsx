import { Link, Route, Routes } from "react-router-dom";

import Capture from "./components/Capture";
import { DisclaimerDetails, DisclaimerGate } from "./components/Disclaimer";
import History from "./components/History";

export default function App() {
  const today = new Date().toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
  });

  return (
    <div className="mx-auto flex min-h-screen max-w-2xl flex-col px-4 py-6">
      <header className="mb-4 flex items-center justify-between">
        <Link to="/" className="text-xl font-semibold tracking-tight">
          FaceCheck
        </Link>
        <span className="text-sm text-slate-500">Today · {today}</span>
      </header>

      <main className="flex-1">
        <DisclaimerGate>
          <Routes>
            <Route path="/" element={<Capture />} />
            <Route path="/history" element={<History />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </DisclaimerGate>
      </main>

      <footer className="mt-8 border-t border-slate-200 pt-4 text-xs text-slate-400">
        <p>
          <strong className="text-slate-600">
            FaceCheck is a research prototype, not a medical device.
          </strong>{" "}
          Scores and alerts are informational only and are not a diagnosis.
          Selfies are analyzed by Anthropic's Claude API in real time and
          are not stored on our server — only your score, signal labels,
          and the date are saved.
        </p>
        <DisclaimerDetails />
      </footer>
    </div>
  );
}

function NotFound() {
  return (
    <div className="card">
      <p className="font-medium">Page not found.</p>
      <Link className="text-sm text-slate-600 underline" to="/">
        Go back home
      </Link>
    </div>
  );
}
