# FaceCheck — Data Privacy & Medical Disclaimer

**Status:** v2026-05-16 working draft.
**Canonical source:** `backend/app/disclaimer.py` (the strings shown in
the app are loaded from there via the `/disclaimer` endpoint).

---

## 1. Medical disclaimer

FaceCheck is a **student research prototype** built for the CSC 675
Capstone in AI at DePaul University. It is **not a medical device** and
has not been reviewed or cleared by the FDA or any other regulator.

The Health Risk Score (1–10), the signals list, and the proactive alerts
are **informational only**. They are not a diagnosis and must not be
used to diagnose, treat, cure, or prevent any disease or condition.

If you are concerned about your health, or if any symptom is persistent,
severe, or worsening, please consult a qualified healthcare professional.
Do not delay seeking professional medical advice because of anything you
see in this app.

This disclaimer appears in three places in the deployed product:

1. A first-visit modal that the user must acknowledge before submitting
   a photo (`frontend/src/components/Disclaimer.tsx → DisclaimerGate`).
2. A slim permanent banner at the top of every page.
3. The footer, with a `<details>` expand for the full text.

---

## 2. What data leaves the user's device

When a user submits a selfie via `/analyze`, the following happens:

1. The browser POSTs the raw image bytes to our backend over HTTPS.
2. The backend resizes the image to **512px on the longest side** and
   re-encodes it as JPEG (quality 88). See `backend/app/utils/image.py`.
3. The resized JPEG is base64-encoded and sent over HTTPS to **Anthropic's
   Claude Vision API** for analysis. See `backend/app/services/vision.py`.
4. The model returns a JSON object containing the score, signals, and
   recommendations. The backend parses this against the `Analysis`
   pydantic schema and returns it to the frontend.

### Third party: Anthropic

Because the analysis itself runs on Anthropic's API, the selfie image is
shared with Anthropic. Per Anthropic's default API policy at the time of
writing (2026-05-16):

- Inputs and outputs sent through the API **are not used to train**
  Anthropic's models.
- Anthropic retains API logs for **up to 30 days** for abuse-monitoring
  purposes, after which they are deleted.

Users should review Anthropic's current
[Commercial Terms of Service](https://www.anthropic.com/legal/commercial-terms)
and [Privacy Policy](https://www.anthropic.com/legal/privacy) for the
most up-to-date terms.

---

## 3. What FaceCheck stores

### Stored

In the `daily_score` table (SQLite locally, Postgres on Railway in prod):

- `on_date` — ISO date of the check-in.
- `score` — integer 1–10.
- `signals` — JSON array of signal *labels* (e.g. `"eye_bags"`) drawn
  from the closed vocabulary in `backend/app/prompts/facial_analyst.md`.
- `created_at` — timestamp of the row insertion.

### Not stored

- **The selfie image itself.** Image bytes live only in server memory
  for the duration of a single `/analyze` request. They are not written
  to disk, not written to the database, not logged.
- **Biometric identifiers.** We do not compute, derive, or store face
  embeddings, landmarks, geometry, or any template that could be used
  to re-identify a person.
- **Demographic, contact, or location data.**
- **Free-text notes from the model** (`reasoning`, `note`,
  `recommendations.action`) — these are returned to the user but only
  the structured score + signal labels are persisted.

### Auditable in code

The privacy invariant is documented inline in
`backend/app/api/routes.py` (search for `PRIVACY INVARIANT`). After the
analysis completes the local `image_bytes` reference is explicitly
deleted (`del image_bytes`) to make the intent auditable. The DB
insertion call (`insert_score`) takes only `(date, score, signal_labels)`
— it has no parameter that would accept the image.

---

## 4. User controls

- **Acknowledgement.** First-visit modal requires explicit "I
  understand — continue" before the app is usable. Stored in
  `localStorage` under a versioned key so bumping the backend `version`
  in `disclaimer.py` re-prompts every user.
- **Transparency.** The full privacy text is always reachable from the
  footer via the "Medical & privacy details" expand.
- **Deletion.** Because we only store anonymous daily scores keyed by
  date (single implicit user in the MVP), there is no personally
  identifying record to delete. When we add multi-user auth, a
  `DELETE /me/history` endpoint will be required before public launch.

---

## 5. Open issues / future work

- **Multi-tenant.** When user accounts are added, we will need:
  per-user data isolation, an account-deletion endpoint, and the
  ability to export one's own history (data-portability).
- **Region-specific compliance.** This prototype is not currently
  designed to comply with HIPAA (US), GDPR (EU), or PIPL (CN). The
  app is gated behind a non-medical disclaimer and intended for
  classroom demo and small pilots only.
- **Image-quality entries.** When the model emits
  `image_quality_insufficient`, the entry is currently still stored.
  A future change will skip the DB insert in that case so blurry days
  don't pollute trend averages.
