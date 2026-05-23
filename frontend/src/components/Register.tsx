import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";

import { ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { useI18n } from "../lib/i18n";

export default function Register() {
  const { user, register } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Already signed in — no reason to show the form.
  if (user) return <Navigate to="/" replace />;

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    if (password.length < 8) {
      setError(t("register.errShort"));
      return;
    }
    if (password !== confirm) {
      setError(t("register.errMismatch"));
      return;
    }

    setBusy(true);
    try {
      await register(email.trim(), password);
      navigate("/");
    } catch (err) {
      // 409 = email already registered; anything else is a generic message.
      setError(
        err instanceof ApiError && err.status === 409
          ? t("register.errTaken")
          : t("register.errGeneric"),
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="card mx-auto max-w-sm space-y-5">
      <div>
        <h1 className="text-lg font-semibold">{t("register.title")}</h1>
        <p className="mt-1 text-sm text-slate-500">{t("register.subtitle")}</p>
      </div>

      <form onSubmit={onSubmit} className="space-y-4">
        <div>
          <label className="label" htmlFor="email">
            {t("register.email")}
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
            {t("register.password")}
          </label>
          <input
            id="password"
            type="password"
            required
            autoComplete="new-password"
            minLength={8}
            maxLength={72}
            className="input"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          <p className="mt-1 text-xs text-slate-400">
            {t("register.passwordHint")}
          </p>
        </div>

        <div>
          <label className="label" htmlFor="confirm">
            {t("register.confirm")}
          </label>
          <input
            id="confirm"
            type="password"
            required
            autoComplete="new-password"
            minLength={8}
            maxLength={72}
            className="input"
            value={confirm}
            onChange={(e) => setConfirm(e.target.value)}
          />
        </div>

        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-800">
            {error}
          </div>
        )}

        <button type="submit" className="btn-primary w-full" disabled={busy}>
          {busy ? t("register.submitting") : t("register.submit")}
        </button>
      </form>

      <p className="text-center text-sm text-slate-500">
        {t("register.haveAccount")}{" "}
        <Link
          to="/login"
          className="font-medium text-slate-900 underline-offset-2 hover:underline"
        >
          {t("register.signin")}
        </Link>
      </p>

      <p className="border-t border-slate-100 pt-4 text-center text-sm text-slate-500">
        {t("register.tryIt")}{" "}
        <Link
          to="/"
          className="font-medium text-slate-900 underline-offset-2 hover:underline"
        >
          {t("register.continueGuest")}
        </Link>
      </p>
    </div>
  );
}
