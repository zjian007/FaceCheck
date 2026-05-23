import { type ReactNode } from "react";
import { Link, Route, Routes, useNavigate } from "react-router-dom";

import Capture from "./components/Capture";
import { DisclaimerDetails, DisclaimerGate } from "./components/Disclaimer";
import History from "./components/History";
import Login from "./components/Login";
import Register from "./components/Register";
import { useAuth } from "./lib/auth";
import { useI18n } from "./lib/i18n";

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
  const { t } = useI18n();

  if (loading) {
    return (
      <div className="card text-center text-sm text-slate-500">
        {t("common.loading")}
      </div>
    );
  }
  return <DisclaimerGate>{children}</DisclaimerGate>;
}

/** EN / 中文 toggle. Shows the language you'd switch *to*. */
function LanguageToggle() {
  const { lang, setLang } = useI18n();
  return (
    <button
      type="button"
      onClick={() => setLang(lang === "en" ? "zh" : "en")}
      className="rounded-lg border border-slate-300 px-2 py-1 text-xs font-medium text-slate-600 hover:bg-slate-100"
      aria-label={lang === "en" ? "切换到中文" : "Switch to English"}
    >
      {lang === "en" ? "中文" : "EN"}
    </button>
  );
}

/** Top bar — language toggle plus the signed-in user or a sign-in link. */
function Header() {
  const { user, logout } = useAuth();
  const { t } = useI18n();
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
      <div className="flex items-center gap-3 text-sm">
        <LanguageToggle />
        {user ? (
          <>
            <span className="hidden text-slate-500 sm:inline">
              {user.email}
            </span>
            <button
              type="button"
              onClick={handleSignOut}
              className="text-slate-600 underline-offset-2 hover:underline"
            >
              {t("header.signOut")}
            </button>
          </>
        ) : (
          <Link
            to="/login"
            className="text-slate-600 underline-offset-2 hover:underline"
          >
            {t("header.signIn")}
          </Link>
        )}
      </div>
    </header>
  );
}

function Footer() {
  const { t } = useI18n();
  return (
    <footer className="mt-8 border-t border-slate-200 pt-4 text-xs text-slate-400">
      <p>
        <strong className="text-slate-600">{t("footer.tagline")}</strong>{" "}
        {t("footer.body")}
      </p>
      <DisclaimerDetails />
    </footer>
  );
}

function NotFound() {
  const { t } = useI18n();
  return (
    <div className="card">
      <p className="font-medium">{t("notFound.title")}</p>
      <Link className="text-sm text-slate-600 underline" to="/">
        {t("notFound.back")}
      </Link>
    </div>
  );
}
