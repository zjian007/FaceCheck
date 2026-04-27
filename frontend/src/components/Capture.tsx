import { useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { api, ApiError } from "../lib/api";
import type { AnalyzeResponse } from "../lib/types";
import Result from "./Result";

type Mode = "idle" | "submitting" | "done" | "error";

export default function Capture() {
  const navigate = useNavigate();
  const cameraRef = useRef<HTMLInputElement | null>(null);
  const fileRef = useRef<HTMLInputElement | null>(null);

  const [preview, setPreview] = useState<string | null>(null);
  const [mode, setMode] = useState<Mode>("idle");
  const [error, setError] = useState<string | null>(null);
  const [response, setResponse] = useState<AnalyzeResponse | null>(null);

  async function submit(file: File) {
    setMode("submitting");
    setError(null);
    setPreview(URL.createObjectURL(file));
    try {
      const out = await api.analyze(file);
      setResponse(out);
      setMode("done");
    } catch (e) {
      const msg =
        e instanceof ApiError
          ? `Server error (${e.status}): ${e.message}`
          : e instanceof Error
            ? e.message
            : "Unknown error";
      setError(msg);
      setMode("error");
    }
  }

  function onPick(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (file) void submit(file);
    // Allow re-selecting the same file
    e.target.value = "";
  }

  function reset() {
    setPreview(null);
    setResponse(null);
    setError(null);
    setMode("idle");
  }

  // After a successful analysis, render the Result screen inline.
  if (mode === "done" && response) {
    return (
      <Result
        response={response}
        photoPreview={preview}
        onReset={reset}
        onViewHistory={() => navigate("/history")}
      />
    );
  }

  return (
    <div className="space-y-5">
      <div className="card">
        <div className="aspect-[4/3] w-full overflow-hidden rounded-xl bg-slate-100">
          {preview ? (
            <img
              src={preview}
              alt="Your selfie preview"
              className="h-full w-full object-cover"
            />
          ) : (
            <div className="flex h-full w-full items-center justify-center text-slate-400">
              <svg
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.5"
                className="h-12 w-12"
                aria-hidden="true"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="M6.75 7.5h.75m-.75 0H4.5a1.5 1.5 0 00-1.5 1.5v9a1.5 1.5 0 001.5 1.5h15a1.5 1.5 0 001.5-1.5V9a1.5 1.5 0 00-1.5-1.5h-2.25M6.75 7.5L8 5.25h8L17.25 7.5M12 18a4.5 4.5 0 100-9 4.5 4.5 0 000 9z"
                />
              </svg>
            </div>
          )}
        </div>

        <div className="mt-5 flex flex-col gap-2 sm:flex-row">
          <button
            type="button"
            className="btn-primary flex-1"
            disabled={mode === "submitting"}
            onClick={() => cameraRef.current?.click()}
          >
            {mode === "submitting" ? "Analyzing..." : "Take selfie"}
          </button>
          <button
            type="button"
            className="btn-secondary flex-1"
            disabled={mode === "submitting"}
            onClick={() => fileRef.current?.click()}
          >
            Upload photo
          </button>
        </div>

        {/* Phone: opens front camera. Desktop: opens file picker. */}
        <input
          ref={cameraRef}
          type="file"
          accept="image/*"
          capture="user"
          className="hidden"
          onChange={onPick}
        />
        <input
          ref={fileRef}
          type="file"
          accept="image/*"
          className="hidden"
          onChange={onPick}
        />

        <p className="mt-4 text-xs text-slate-500">
          Your photo is analyzed in real time and not stored on the server.
        </p>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          <strong>Couldn't analyze the photo.</strong> {error}
        </div>
      )}

      <div className="text-center">
        <Link
          to="/history"
          className="text-sm text-slate-600 underline-offset-2 hover:underline"
        >
          See history →
        </Link>
      </div>
    </div>
  );
}
