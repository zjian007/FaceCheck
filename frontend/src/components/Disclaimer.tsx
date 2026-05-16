import { useEffect, useState } from "react";

import { api } from "../lib/api";
import type { DisclaimerResponse } from "../lib/types";

const ACK_KEY = "facecheck.disclaimer.ack.v1";

/**
 * Disclaimer surface.
 *
 * Three pieces, all driven by the backend's /disclaimer endpoint so legal
 * text never drifts between client and server:
 *
 *  1. First-visit modal — must be acknowledged before using the app. The
 *     ack is stored in localStorage under a versioned key so we can force
 *     re-ack when the policy changes (bump the backend `version`).
 *  2. A permanent slim banner under the header reminding users this isn't
 *     a medical device and the photo is sent for analysis.
 *  3. A `<DisclaimerDetails />` block (rendered separately) with the long
 *     versions behind <details> for users who want the full text.
 */
export function DisclaimerGate({ children }: { children: React.ReactNode }) {
  const [policy, setPolicy] = useState<DisclaimerResponse | null>(null);
  const [acked, setAcked] = useState<boolean>(false);
  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    api
      .disclaimer()
      .then((d) => {
        if (cancelled) return;
        setPolicy(d);
        const stored = localStorage.getItem(ACK_KEY);
        // Re-prompt if the backend bumped the policy version.
        setAcked(stored === d.version);
      })
      .catch((e) => {
        if (!cancelled) setLoadError(String(e?.message ?? e));
      });
    return () => {
      cancelled = true;
    };
  }, []);

  function accept() {
    if (!policy) return;
    localStorage.setItem(ACK_KEY, policy.version);
    setAcked(true);
  }

  if (loadError) {
    // Don't block the app on a transient /disclaimer fetch failure —
    // surface the short fallback inline and let the user continue.
    return (
      <>
        <div className="mb-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">
          <strong>Notice.</strong> FaceCheck is a research prototype, not a
          medical device. Output is informational only. Your selfie is sent
          to Anthropic's Claude API for analysis and is not stored by our
          server.
        </div>
        {children}
      </>
    );
  }

  if (!policy) {
    return (
      <div className="card text-sm text-slate-500">Loading…</div>
    );
  }

  return (
    <>
      {/* Slim permanent strip — visible even after ack. */}
      <div className="mb-3 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600">
        <span className="font-semibold text-slate-800">Not a medical device.</span>{" "}
        {policy.medical_short}
      </div>

      {/* First-visit modal — blocks the app until acknowledged. */}
      {!acked && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="disclaimer-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
        >
          <div className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl bg-white p-6 shadow-xl">
            <h2
              id="disclaimer-title"
              className="text-lg font-semibold text-slate-900"
            >
              Before you continue
            </h2>

            <section className="mt-4">
              <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
                Medical disclaimer
              </h3>
              <p className="mt-1 text-sm leading-relaxed text-slate-800">
                {policy.medical_long}
              </p>
            </section>

            <section className="mt-4">
              <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
                Privacy
              </h3>
              <pre className="mt-1 whitespace-pre-wrap font-sans text-sm leading-relaxed text-slate-800">
                {policy.privacy_long}
              </pre>
            </section>

            <p className="mt-4 text-xs text-slate-500">
              Policy version {policy.version}. You can reopen this notice
              any time from the footer.
            </p>

            <button
              type="button"
              className="btn-primary mt-5 w-full"
              onClick={accept}
            >
              I understand — continue
            </button>
          </div>
        </div>
      )}

      {children}
    </>
  );
}

/**
 * Footer link + collapsible details. Stays in the DOM after acknowledgement
 * so a user can revisit the full policy without clearing storage.
 */
export function DisclaimerDetails() {
  const [policy, setPolicy] = useState<DisclaimerResponse | null>(null);

  useEffect(() => {
    let cancelled = false;
    api
      .disclaimer()
      .then((d) => {
        if (!cancelled) setPolicy(d);
      })
      .catch(() => {
        /* silent — DisclaimerGate already surfaced the error path */
      });
    return () => {
      cancelled = true;
    };
  }, []);

  if (!policy) return null;

  return (
    <details className="mt-2 text-xs text-slate-500">
      <summary className="cursor-pointer select-none underline-offset-2 hover:underline">
        Medical & privacy details
      </summary>
      <div className="mt-2 space-y-3 rounded-lg border border-slate-200 bg-white p-3 text-slate-700">
        <section>
          <h4 className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
            Medical disclaimer
          </h4>
          <p className="mt-1 leading-relaxed">{policy.medical_long}</p>
        </section>
        <section>
          <h4 className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
            Privacy
          </h4>
          <pre className="mt-1 whitespace-pre-wrap font-sans leading-relaxed">
            {policy.privacy_long}
          </pre>
        </section>
        <p className="text-[11px] text-slate-400">
          Policy version {policy.version}.
        </p>
      </div>
    </details>
  );
}
