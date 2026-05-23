import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";

import { ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { useI18n } from "../lib/i18n";

export default function Login() {
  const { user, login } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Already signed in — no reason to show the form.
  if (user) return <Navigate to="/" replace />;

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await login(email.trim(), password);
      navigate("/");
    } catch (err) {
      // 401 = bad credentials; anything else gets a generic localized message.
      setError(
        err instanceof ApiError && err.status === 401
          ? t("login.errBadCreds")
          : t("login.errGeneric"),
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="card mx-auto max-w-sm space-y-5">
      <div>
        <h1 className="text-lg font-semibold">{t("login.title")}</h1>
        <p className="mt-1 text-sm text-slate-500">{t("login.subtitle")}</p>
      </div>

      <form onSubmit={onSubmit} className="space-y-4">
        <div>
          <label className="label" htmlFor="email">
            {t("login.email")}
          </label>
          <input
            id="email"
            type="email"
            required
            autoComplete="email"
            className="input"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>

        <div>
          <label className="label" htmlFor="password">
            {t("login.password")}
          </label>
          <input
            id="password"
            type="password"
            required
            autoComplete="current-password"
            className="input"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </div>

        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-800">
            {error}
          </div>
        )}

        <button type="submit" className="btn-primary w-full" disabled={busy}>
          {busy ? t("login.submitting") : t("login.submit")}
        </button>
      </form>

      <p className="text-center text-sm text-slate-500">
        {t("login.noAccount")}{" "}
        <Link
          to="/register"
          className="font-medium text-slate-900 underline-offset-2 hover:underline"
        >
          {t("login.createOne")}
        </Link>
      </p>

      <p className="border-t border-slate-100 pt-4 text-center text-sm text-slate-500">
        {t("login.tryIt")}{" "}
        <Link
          to="/"
          className="font-medium text-slate-900 underline-offset-2 hover:underline"
        >
          {t("login.continueGuest")}
        </Link>
      </p>
    </div>
  );
}
