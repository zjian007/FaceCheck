import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  CategoryScale,
  Chart as ChartJS,
  Filler,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Tooltip,
  type ChartOptions,
} from "chart.js";
import { Line } from "react-chartjs-2";

import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { HistoryEntry } from "../lib/types";

ChartJS.register(
  CategoryScale,
  LinearScale,
  LineElement,
  PointElement,
  Filler,
  Tooltip,
  Legend
);

type LoadState =
  | { kind: "loading" }
  | { kind: "ok"; entries: HistoryEntry[] }
  | { kind: "error"; message: string };

/**
 * History page. Saved check-ins belong to an account, so guests see a
 * sign-up prompt instead. Splitting on auth here (rather than inside one
 * component) keeps each branch's hooks unconditional.
 */
export default function History() {
  const { user } = useAuth();
  return user ? <SignedInHistory /> : <GuestHistoryNotice />;
}

/** Shown to guests — history requires an account to persist. */
function GuestHistoryNotice() {
  return (
    <div className="card space-y-4 text-sm text-slate-600">
      <div>
        <h2 className="text-base font-semibold text-slate-900">
          History is saved to your account
        </h2>
        <p className="mt-1 leading-relaxed">
          You're browsing as a guest, so check-ins aren't being saved. Create
          a free account to track your Health Risk Score day-to-day and see
          your trends and alerts.
        </p>
      </div>
      <div className="flex flex-col gap-2 sm:flex-row">
        <Link to="/register" className="btn-primary flex-1 text-center">
          Create a free account
        </Link>
        <Link to="/login" className="btn-secondary flex-1 text-center">
          Sign in
        </Link>
      </div>
      <Link
        to="/"
        className="block text-slate-600 underline-offset-2 hover:underline"
      >
        Back to capture
      </Link>
    </div>
  );
}

function SignedInHistory() {
  const [state, setState] = useState<LoadState>({ kind: "loading" });

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const data = await api.history(30);
        if (!cancelled) setState({ kind: "ok", entries: data.entries });
      } catch (e) {
        if (cancelled) return;
        const msg =
          e instanceof ApiError
            ? `Server error (${e.status}): ${e.message}`
            : e instanceof Error
              ? e.message
              : "Unknown error";
        setState({ kind: "error", message: msg });
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  if (state.kind === "loading") {
    return <div className="card text-sm text-slate-500">Loading history...</div>;
  }

  if (state.kind === "error") {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
        Couldn't load history: {state.message}
      </div>
    );
  }

  return <HistoryView entries={state.entries} />;
}

function HistoryView({ entries }: { entries: HistoryEntry[] }) {
  // Backend returns most-recent first; chart wants chronological.
  const chrono = useMemo(() => [...entries].reverse(), [entries]);

  const sevenDayAvg = useMemo(() => {
    const recent = chrono.slice(-7);
    if (recent.length === 0) return null;
    const sum = recent.reduce((acc, e) => acc + e.score, 0);
    return sum / recent.length;
  }, [chrono]);

  const risingStreak = useMemo(() => {
    let streak = 0;
    for (let i = chrono.length - 1; i > 0; i--) {
      if (chrono[i].score > chrono[i - 1].score) streak++;
      else break;
    }
    return streak;
  }, [chrono]);

  if (entries.length === 0) {
    return (
      <div className="card space-y-3 text-sm text-slate-600">
        <p>No check-ins yet. Take your first selfie to start your history.</p>
        <Link to="/" className="text-slate-900 underline">
          Go to capture →
        </Link>
      </div>
    );
  }

  const data = {
    labels: chrono.map((e) =>
      new Date(e.date).toLocaleDateString(undefined, {
        month: "short",
        day: "numeric",
      })
    ),
    datasets: [
      {
        label: "Health Risk Score",
        data: chrono.map((e) => e.score),
        borderColor: "#0f172a",
        backgroundColor: "rgba(15, 23, 42, 0.08)",
        fill: true,
        tension: 0.3,
        pointRadius: 4,
        pointBackgroundColor: chrono.map((e) =>
          e.score <= 4 ? "#16a34a" : e.score <= 7 ? "#eab308" : "#dc2626"
        ),
      },
    ],
  };

  const options: ChartOptions<"line"> = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { display: false },
      tooltip: {
        callbacks: {
          afterBody: (items) => {
            const idx = items[0]?.dataIndex;
            if (idx === undefined) return "";
            const signals = chrono[idx]?.signals ?? [];
            return signals.length ? `Signals: ${signals.join(", ")}` : "";
          },
        },
      },
    },
    scales: {
      y: {
        min: 0,
        max: 10,
        ticks: { stepSize: 2 },
        grid: { color: "#e2e8f0" },
      },
      x: { grid: { display: false } },
    },
  };

  return (
    <div className="space-y-5">
      <section className="card">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500">
          Last 30 days
        </h2>
        <div className="h-64">
          <Line data={data} options={options} />
        </div>
        <div className="mt-3 flex flex-wrap gap-2 text-xs">
          {sevenDayAvg !== null && (
            <span className="rounded-full bg-slate-100 px-3 py-1 text-slate-700">
              7-day avg: <strong>{sevenDayAvg.toFixed(1)}</strong>
            </span>
          )}
          {risingStreak >= 2 && (
            <span className="rounded-full bg-amber-100 px-3 py-1 text-amber-800">
              Rising streak: <strong>{risingStreak} days</strong>
            </span>
          )}
        </div>
      </section>

      <section className="card">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500">
          Entries
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="text-xs uppercase tracking-wide text-slate-500">
              <tr>
                <th className="py-2 pr-4 font-medium">Date</th>
                <th className="py-2 pr-4 font-medium">Score</th>
                <th className="py-2 font-medium">Top signals</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {entries.map((e) => (
                <tr key={e.date}>
                  <td className="py-2 pr-4 tabular-nums">{e.date}</td>
                  <td className="py-2 pr-4 tabular-nums font-medium">
                    {e.score.toFixed(1)}
                  </td>
                  <td className="py-2 text-slate-600">
                    {e.signals.length === 0 ? "-" : e.signals.join(", ")}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <div>
        <Link to="/" className="btn-secondary w-full">
          Back to capture
        </Link>
      </div>
    </div>
  );
}
