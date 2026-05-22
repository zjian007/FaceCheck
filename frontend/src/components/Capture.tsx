import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { AnalyzeResponse } from "../lib/types";
import Result from "./Result";

type Mode = "idle" | "camera" | "submitting" | "done" | "error";

/** Today's date as a local-time 'YYYY-MM-DD' string (for the date input). */
function localTodayIso(): string {
  const d = new Date();
  return (
    `${d.getFullYear()}-` +
    `${String(d.getMonth() + 1).padStart(2, "0")}-` +
    `${String(d.getDate()).padStart(2, "0")}`
  );
}

export default function Capture() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const fileRef = useRef<HTMLInputElement | null>(null);
  const fallbackCameraRef = useRef<HTMLInputElement | null>(null);
  const backfillFileRef = useRef<HTMLInputElement | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  const [preview, setPreview] = useState<string | null>(null);
  const [mode, setMode] = useState<Mode>("idle");
  const [error, setError] = useState<string | null>(null);
  const [response, setResponse] = useState<AnalyzeResponse | null>(null);
  // Date for backfilling a historical photo (empty = none chosen yet).
  const [backfillDate, setBackfillDate] = useState("");

  // Always release the camera when the component unmounts.
  useEffect(() => {
    return () => stopStream();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Attach the live stream after the <video> element is rendered.
  useEffect(() => {
    if (mode === "camera" && videoRef.current && streamRef.current) {
      videoRef.current.srcObject = streamRef.current;
      void videoRef.current.play();
    }
  }, [mode]);

  function stopStream() {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
  }

  async function startCamera() {
    setError(null);

    // Older browsers (or non-HTTPS contexts) -- fall back to native input.
    if (!navigator.mediaDevices?.getUserMedia) {
      fallbackCameraRef.current?.click();
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: "user",
          width: { ideal: 1280 },
          height: { ideal: 960 },
        },
        audio: false,
      });
      streamRef.current = stream;
      setMode("camera");
    } catch (err) {
      console.warn("getUserMedia failed:", err);
      fallbackCameraRef.current?.click();
    }
  }

  function cancelCamera() {
    stopStream();
    setMode("idle");
  }

  async function captureFrame() {
    const video = videoRef.current;
    if (!video || video.readyState < 2) return;

    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    const blob = await new Promise<Blob | null>((resolve) =>
      canvas.toBlob((b) => resolve(b), "image/jpeg", 0.92)
    );
    if (!blob) return;

    stopStream();
    const file = new File([blob], "selfie.jpg", { type: "image/jpeg" });
    void submit(file);
  }

  /**
   * Send a photo for analysis.
   * @param capturedOn Optional 'YYYY-MM-DD' — set when backfilling a past
   *                   photo; omit for a normal "today" check-in.
   */
  async function submit(file: File, capturedOn?: string) {
    setMode("submitting");
    setError(null);
    setPreview(URL.createObjectURL(file));
    try {
      const out = await api.analyze(file, capturedOn);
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

  function onPickBackfill(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (file && backfillDate) void submit(file, backfillDate);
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

  const busy = mode === "submitting";

  return (
    <div className="space-y-5">
      {!user && (
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-600">
          You're using FaceCheck as a <strong>guest</strong> — your result is
          shown once and <strong>not saved</strong>.{" "}
          <Link
            to="/register"
            className="font-medium text-slate-900 underline-offset-2 hover:underline"
          >
            Create a free account
          </Link>{" "}
          or{" "}
          <Link
            to="/login"
            className="font-medium text-slate-900 underline-offset-2 hover:underline"
          >
            sign in
          </Link>{" "}
          to track your Health Risk Score over time.
        </div>
      )}

      <div className="card">
        <div className="aspect-[4/3] w-full overflow-hidden rounded-xl bg-slate-100">
          {mode === "camera" ? (
            <video
              ref={videoRef}
              autoPlay
              playsInline
              muted
              className="h-full w-full -scale-x-100 object-cover"
            />
          ) : preview ? (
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

        {mode === "camera" ? (
          <div className="mt-5 flex flex-col gap-2 sm:flex-row">
            <button
              type="button"
              className="btn-primary flex-1"
              onClick={() => void captureFrame()}
            >
              Capture
            </button>
            <button
              type="button"
              className="btn-secondary flex-1"
              onClick={cancelCamera}
            >
              Cancel
            </button>
          </div>
        ) : (
          <div className="mt-5 flex flex-col gap-2 sm:flex-row">
            <button
              type="button"
              className="btn-primary flex-1"
              disabled={busy}
              onClick={() => void startCamera()}
            >
              {busy ? "Analyzing..." : "Take selfie"}
            </button>
            <button
              type="button"
              className="btn-secondary flex-1"
              disabled={busy}
              onClick={() => fileRef.current?.click()}
            >
              Upload photo
            </button>
          </div>
        )}

        {/* Fallback only -- used if getUserMedia is unavailable or denied. */}
        <input
          ref={fallbackCameraRef}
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
          Your selfie is sent to Anthropic's Claude API for one-time
          analysis and is <strong>not saved</strong> on our server.{" "}
          {user
            ? "Only your score, signal labels, and the date are stored."
            : "As a guest, nothing at all is stored — your result is shown once."}{" "}
          See the footer for details.
        </p>
      </div>

      {/* Backfill: add a photo from an earlier date to build up history.
          Signed-in only — backfilling writes to the user's saved history. */}
      {mode !== "camera" && user && (
        <div className="card space-y-3">
          <div>
            <h2 className="text-sm font-semibold text-slate-900">
              Add a past photo
            </h2>
            <p className="mt-1 text-xs text-slate-500">
              Upload an older selfie and set the date it was taken to fill
              in your history. One entry per day &mdash; re-uploading the
              same date replaces it.
            </p>
          </div>
          <div className="flex flex-col gap-2 sm:flex-row sm:items-end">
            <div className="flex-1">
              <label className="label" htmlFor="backfill-date">
                Date taken
              </label>
              <input
                id="backfill-date"
                type="date"
                max={localTodayIso()}
                className="input"
                value={backfillDate}
                disabled={busy}
                onChange={(e) => setBackfillDate(e.target.value)}
              />
            </div>
            <button
              type="button"
              className="btn-secondary sm:flex-none"
              disabled={busy || !backfillDate}
              onClick={() => backfillFileRef.current?.click()}
            >
              Choose past photo
            </button>
          </div>
          {!backfillDate && (
            <p className="text-xs text-slate-400">
              Pick a date first, then choose the photo.
            </p>
          )}
          <input
            ref={backfillFileRef}
            type="file"
            accept="image/*"
            className="hidden"
            onChange={onPickBackfill}
          />
        </div>
      )}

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
          See history -&gt;
        </Link>
      </div>
    </div>
  );
}
