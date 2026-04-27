import { Link, Route, Routes } from "react-router-dom";

import Capture from "./components/Capture";
import History from "./components/History";

export default function App() {
  const today = new Date().toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
  });

  return (
    <div className="mx-auto flex min-h-screen max-w-2xl flex-col px-4 py-6">
      <header className="mb-6 flex items-center justify-between">
        <Link to="/" className="text-xl font-semibold tracking-tight">
          FaceCheck
        </Link>
        <span className="text-sm text-slate-500">Today · {today}</span>
      </header>

      <main className="flex-1">
        <Routes>
          <Route path="/" element={<Capture />} />
          <Route path="/history" element={<History />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>

      <footer className="mt-8 border-t border-slate-200 pt-4 text-xs text-slate-400">
        FaceCheck is a research prototype, not a medical device. Output is
        informational only.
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
