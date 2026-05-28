import type { AnalyzeResponse, AlertSeverity } from "../lib/types";
import { zoneFor } from "../lib/types";
import { regionLabel, signalLabel, useI18n } from "../lib/i18n";

interface Props {
  response: AnalyzeResponse;
  photoPreview: string | null;
  onReset: () => void;
  onViewHistory: () => void;
}

type Zone = "green" | "yellow" | "red";

const ZONE_STYLE: Record<Zone, string> = {
  green: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  yellow: "bg-amber-50 text-amber-700 ring-amber-200",
  red: "bg-red-50 text-red-700 ring-red-200",
};

const ZONE_LABEL_KEY: Record<Zone, string> = {
  green: "result.zoneGreen",
  yellow: "result.zoneYellow",
  red: "result.zoneRed",
};

const ALERT_STYLE: Record<AlertSeverity, string> = {
  info: "border-blue-200 bg-blue-50 text-blue-800",
  warn: "border-amber-200 bg-amber-50 text-amber-800",
  alert: "border-red-300 bg-red-50 text-red-900",
};

const ALERT_LABEL_KEY: Record<AlertSeverity, string> = {
  info: "result.alertInfo",
  warn: "result.alertWarn",
  alert: "result.alertAlert",
};

const SEVERITY_BADGE: Record<"mild" | "moderate" | "severe", string> = {
  mild: "bg-slate-100 text-slate-700",
  moderate: "bg-amber-100 text-amber-800",
  severe: "bg-red-100 text-red-800",
};

const PRIORITY_BADGE: Record<"low" | "medium" | "high", string> = {
  low: "bg-slate-100 text-slate-700",
  medium: "bg-amber-100 text-amber-800",
  high: "bg-red-100 text-red-800",
};

export default function Result({
  response,
  photoPreview,
  onReset,
  onViewHistory,
}: Props) {
  const { t, lang } = useI18n();
  const { analysis, alert } = response;
  const zone = zoneFor(analysis.score);

  // AI-side detection of capture-quality issues. When the model sees makeup
  // or a non-neutral expression, we still show the score but warn the user
  // that the reading is less reliable than usual.
  const showMakeupCaveat = analysis.makeup_detected ?? false;
  const showSmileCaveat = analysis.smile_detected ?? false;
  const caveatKey =
    showMakeupCaveat && showSmileCaveat
      ? "result.caveatBoth"
      : showMakeupCaveat
        ? "result.caveatMakeup"
        : showSmileCaveat
          ? "result.caveatSmile"
          : null;

  return (
    <div className="space-y-5">
      {caveatKey && (
        <div
          role="status"
          className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900"
        >
          <p className="font-semibold">{t("result.caveatTitle")}</p>
          <p className="mt-1">{t(caveatKey)}</p>
        </div>
      )}

      {alert.triggered && (
        <div
          role="alert"
          className={`rounded-xl border p-4 text-sm ${ALERT_STYLE[alert.severity]}`}
        >
          <p className="font-semibold">{t(ALERT_LABEL_KEY[alert.severity])}</p>
          <p>{alert.reason}</p>
          <p className="mt-2 text-xs italic opacity-80">
            {t("result.alertDisclaimer")}
          </p>
        </div>
      )}

      <div className="card">
        <div className="flex flex-col items-center gap-4 sm:flex-row sm:items-stretch">
          {photoPreview && (
            <img
              src={photoPreview}
              alt={t("result.submittedAlt")}
              className="h-32 w-32 rounded-xl object-cover ring-1 ring-slate-200"
            />
          )}
          <div
            className={`flex flex-1 flex-col items-center justify-center rounded-xl p-4 ring-1 ${ZONE_STYLE[zone]}`}
          >
            <div className="text-5xl font-bold tabular-nums">
              {analysis.score.toFixed(1)}
              <span className="text-2xl text-slate-400"> / 10</span>
            </div>
            <div className="mt-1 text-sm font-medium uppercase tracking-wide">
              {t(ZONE_LABEL_KEY[zone])}
            </div>
            <p className="mt-2 text-center text-[11px] text-slate-500">
              {t("result.informational")}
            </p>
          </div>
        </div>
      </div>

      <section className="card">
        <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
          {t("result.why")}
        </h2>
        <p className="text-sm leading-relaxed text-slate-800">
          {analysis.reasoning}
        </p>
      </section>

      <section className="card">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500">
          {t("result.signals")}
        </h2>
        {analysis.signals.length === 0 ? (
          <p className="text-sm text-slate-500">{t("result.noSignals")}</p>
        ) : (
          <ul className="divide-y divide-slate-100">
            {analysis.signals.map((s, i) => (
              <li
                key={`${s.label}-${i}`}
                className="flex items-start justify-between gap-3 py-2.5"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="rounded bg-slate-100 px-1.5 py-0.5 text-xs text-slate-600">
                      {regionLabel(s.region, lang)}
                    </span>
                    <span className="text-sm font-medium">
                      {signalLabel(s.label, lang)}
                    </span>
                  </div>
                  <p className="mt-1 text-sm text-slate-600">{s.note}</p>
                </div>
                <span
                  className={`shrink-0 rounded-full px-2 py-0.5 text-xs font-medium ${SEVERITY_BADGE[s.severity]}`}
                >
                  {t(`severity.${s.severity}`)}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="card">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500">
          {t("result.recommendations")}
        </h2>
        {analysis.recommendations.length === 0 ? (
          <p className="text-sm text-slate-500">
            {t("result.noRecommendations")}
          </p>
        ) : (
          <ul className="space-y-2">
            {analysis.recommendations.map((r, i) => (
              <li key={i} className="flex items-start gap-3 text-sm">
                <span
                  className={`mt-0.5 shrink-0 rounded-full px-2 py-0.5 text-xs font-semibold uppercase ${PRIORITY_BADGE[r.priority]}`}
                >
                  {t(`priority.${r.priority}`)}
                </span>
                <span className="text-slate-800">{r.action}</span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <div className="flex flex-col gap-2 sm:flex-row">
        <button
          type="button"
          className="btn-primary flex-1"
          onClick={onViewHistory}
        >
          {t("result.viewHistory")}
        </button>
        <button type="button" className="btn-secondary flex-1" onClick={onReset}>
          {t("result.newPhoto")}
        </button>
      </div>
    </div>
  );
}
