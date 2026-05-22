"""
Canonical disclaimer + privacy text for FaceCheck.

Single source of truth: the backend exposes these strings via `/disclaimer`
so the frontend, the API docs, and any future surface (mobile app, email
digest) all show the same wording. If legal text changes, change it here.

Two separable concepts kept on purpose:
  - MEDICAL_DISCLAIMER → what the product is *not* (a diagnosis / device).
  - PRIVACY_NOTICE     → what we do and don't do with user data.
"""
from __future__ import annotations

MEDICAL_DISCLAIMER_SHORT = (
    "FaceCheck is a research prototype and is NOT a medical device. "
    "Scores and alerts are informational signals, not a diagnosis."
)

MEDICAL_DISCLAIMER_LONG = (
    "FaceCheck is a student research prototype built for CSC 675 (DePaul "
    "University) and is NOT a medical device. The Health Risk Score, "
    "signals, and proactive alerts are informational only and must not be "
    "used to diagnose, treat, cure, or prevent any disease or condition. "
    "Do not delay seeking professional medical advice because of anything "
    "you see in this app. If you are concerned about your health, or if "
    "any symptom is persistent, severe, or worsening, please consult a "
    "qualified healthcare professional."
)

PRIVACY_NOTICE_SHORT = (
    "Your selfie is sent to Anthropic's Claude API for one-time analysis "
    "and is not saved on our server. Only your score, signal labels, and "
    "the date are stored."
)

PRIVACY_NOTICE_LONG = (
    "What we do with your selfie:\n"
    "  1. The image is held in server memory only for the duration of one "
    "request. It is resized to 512px on the longest side and re-encoded as "
    "JPEG before being sent on for analysis.\n"
    "  2. The resized image is sent over HTTPS to Anthropic's Claude Vision "
    "API for the analysis itself. Per Anthropic's default API policy, API "
    "inputs and outputs are not used to train their models, and API logs "
    "are retained for up to 30 days for abuse monitoring before deletion.\n"
    "  3. Once the API responds, the image bytes go out of scope on our "
    "server and are not written to disk or to the database.\n"
    "\n"
    "What we keep:\n"
    "  • Your account email address and a securely hashed (bcrypt) "
    "password. We never store the password itself.\n"
    "  • The Health Risk Score (1–10) for each check-in.\n"
    "  • The signal labels the model identified (e.g. 'eye_bags').\n"
    "  • The date of each check-in. Scores are tied to your account, so "
    "only you, when signed in, can see your own history.\n"
    "\n"
    "What we do NOT keep:\n"
    "  • The selfie image itself, in any form.\n"
    "  • Biometric identifiers, face embeddings, or any image-derived "
    "templates that could re-identify you.\n"
    "  • Demographic or location data.\n"
    "\n"
    "You can verify all of this in the open-source code: see "
    "backend/app/api/routes.py and backend/app/db/database.py."
)

# Combined payload returned by the /disclaimer endpoint.
DISCLAIMER_PAYLOAD = {
    "medical_short": MEDICAL_DISCLAIMER_SHORT,
    "medical_long": MEDICAL_DISCLAIMER_LONG,
    "privacy_short": PRIVACY_NOTICE_SHORT,
    "privacy_long": PRIVACY_NOTICE_LONG,
    "version": "2026-05-21",  # bump on substantive policy changes
}
