import { type ReactNode } from "react";
import { Link, Route, Routes, useNavigate } from "react-router-dom";

import Capture from "./components/Capture";
import { DisclaimerDetails, DisclaimerGate } from "./components/Disclaimer";
import History from "./components/History";
import Login from "./components/Login";
import Register from "./components/Register";
import { useAuth } from "./lib/auth";

export default function App() {
  return (
    <div className="mx-auto flex min-h-screen max-w-2xl flex-col px-4 py-6">
      <Header />

      <main className="flex-1">
        <Routes>
          {/* Auth pages */}
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />

          {/* Open to everyone — guests included. Capture works without an
              account; History shows a sign-up prompt to guests. Both stay
              behind the medical/privacy disclaimer gate. */}
          <Route
            path="/"
            element={
              <Gated>
                <Capture />
              </Gated>
            }
          />
          <Route
            path="/history"
            element={
              <Gated>
                <History />
              </Gated>
            }
          />

          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>

      <Footer />
    </div>
  );
}

/**
 * Wrapper for the app's main pages. Waits for any saved token to be
 * validated (so a returning user isn't briefly shown as a guest), then
 * applies the disclaimer gate. Does NOT require a signed-in user —
 * guests are allowed through.
 */
function Gated({ children }: { children: ReactNode }) {
  const { loading } = useAuth();

  if (loading) {
    return (
      <div className="card text-center text-sm text-slate-500">Loading...</div>
    );
  }
  return <DisclaimerGate>{children}</DisclaimerGate>;
}

/** Top bar — shows the signed-in user, or a sign-in link for guests. */
function Header() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  function handleSignOut() {
    logout();
    navigate("/");
  }

  return (
    <header className="mb-4 flex items-center justify-between">
      <Link to="/" className="text-xl font-semibold tracking-tight">
        FaceCheck
      </Link>
      {user ? (
        <div className="flex items-center gap-3 text-sm">
          <span className="hidden text-slate-500 sm:inline">{user.email}</span>
          <button
            type="button"
            onClick={handleSignOut}
            className="text-slate-600 underline-offset-2 hover:underline"
          >
            Sign out
          </button>
        </div>
      ) : (
        <Link
          to="/login"
          className="text-sm text-slate-600 underline-offset-2 hover:underline"
        >
          Sign in
        </Link>
      )}
    </header>
  );
}

function Footer() {
  return (
    <footer className="mt-8 border-t border-slate-200 pt-4 text-xs text-slate-400">
      <p>
        <strong className="text-slate-600">
          FaceCheck is a research prototype, not a medical device.
        </strong>{" "}
        Scores and alerts are informational only and are not a diagnosis.
        Selfies are analyzed by Anthropic's Claude API in real time and are
        not stored on our server — only your score, signal labels, and the
        date are saved.
      </p>
      <DisclaimerDetails />
    </footer>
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
