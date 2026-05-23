"""
Canonical disclaimer + privacy text for FaceCheck.

Single source of truth: the backend exposes these strings via `/disclaimer`
so the frontend, the API docs, and any future surface (mobile app, email
digest) all show the same wording. If legal text changes, change it here.

Two separable concepts kept on purpose:
  - MEDICAL_DISCLAIMER → what the product is *not* (a diagnosis / device).
  - PRIVACY_NOTICE     → what we do and don't do with user data.

Bilingual: each string exists in English ("en") and Simplified Chinese
("zh"). `get_disclaimer_payload(lang)` returns the right set. The `version`
string is shared across languages so switching language never forces the
user to re-acknowledge the policy.
"""
from __future__ import annotations

# Bump on substantive policy changes (shared by both languages).
DISCLAIMER_VERSION = "2026-05-21"


# ---------------------------------------------------------------------------
# English
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Simplified Chinese (简体中文)
# ---------------------------------------------------------------------------

MEDICAL_DISCLAIMER_SHORT_ZH = (
    "FaceCheck 是一个研究原型，并非医疗设备。"
    "分数和提醒只是参考性信号，不构成诊断。"
)

MEDICAL_DISCLAIMER_LONG_ZH = (
    "FaceCheck 是为 CSC 675 课程（DePaul 大学）构建的学生研究原型，并非医疗"
    "设备。健康风险分数、信号和主动提醒仅供参考，不得用于诊断、治疗、治愈或"
    "预防任何疾病或健康状况。请勿因本应用中显示的任何内容而延误寻求专业医疗"
    "建议。如果你担心自己的健康，或任何症状持续、严重或加重，请咨询合格的"
    "医疗专业人员。"
)

PRIVACY_NOTICE_SHORT_ZH = (
    "你的自拍会发送到 Anthropic 的 Claude API 进行一次性分析，不会保存在"
    "我们的服务器上。我们只存储你的分数、信号标签和日期。"
)

PRIVACY_NOTICE_LONG_ZH = (
    "我们如何处理你的自拍：\n"
    "  1. 图像仅在一次请求期间保存在服务器内存中。在发送进行分析之前，它会"
    "被缩放到最长边 512 像素并重新编码为 JPEG。\n"
    "  2. 缩放后的图像通过 HTTPS 发送到 Anthropic 的 Claude Vision API 进行"
    "分析。根据 Anthropic 的默认 API 政策，API 的输入和输出不会用于训练其"
    "模型；API 日志为滥用监测最多保留 30 天，之后删除。\n"
    "  3. API 响应后，图像字节在我们的服务器上即超出作用域，不会写入磁盘"
    "或数据库。\n"
    "\n"
    "我们保留的内容：\n"
    "  • 你的账户邮箱地址，以及经过安全哈希处理（bcrypt）的密码。我们绝不"
    "存储密码本身。\n"
    "  • 每次检查的健康风险分数（1–10）。\n"
    "  • 模型识别出的信号标签（例如 “eye_bags”）。\n"
    "  • 每次检查的日期。分数与你的账户绑定，只有你在登录后才能查看自己的"
    "历史记录。\n"
    "\n"
    "我们不保留的内容：\n"
    "  • 自拍图像本身，以任何形式。\n"
    "  • 生物特征标识符、面部嵌入向量，或任何可用于重新识别你的图像衍生"
    "模板。\n"
    "  • 人口统计或位置信息。\n"
    "\n"
    "你可以在开源代码中验证以上所有内容：参见 backend/app/api/routes.py 和 "
    "backend/app/db/database.py。"
)


# ---------------------------------------------------------------------------
# Combined payloads
# ---------------------------------------------------------------------------

DISCLAIMER_PAYLOADS: dict[str, dict] = {
    "en": {
        "medical_short": MEDICAL_DISCLAIMER_SHORT,
        "medical_long": MEDICAL_DISCLAIMER_LONG,
        "privacy_short": PRIVACY_NOTICE_SHORT,
        "privacy_long": PRIVACY_NOTICE_LONG,
        "version": DISCLAIMER_VERSION,
    },
    "zh": {
        "medical_short": MEDICAL_DISCLAIMER_SHORT_ZH,
        "medical_long": MEDICAL_DISCLAIMER_LONG_ZH,
        "privacy_short": PRIVACY_NOTICE_SHORT_ZH,
        "privacy_long": PRIVACY_NOTICE_LONG_ZH,
        "version": DISCLAIMER_VERSION,
    },
}

# Back-compat: the plain English payload, for any importer that wants it.
DISCLAIMER_PAYLOAD = DISCLAIMER_PAYLOADS["en"]


def get_disclaimer_payload(lang: str = "en") -> dict:
    """Return the disclaimer payload for ``lang``.

    Falls back to English for any unrecognized language code so a bad
    ``?lang=`` value never breaks the endpoint.
    """
    return DISCLAIMER_PAYLOADS.get((lang or "en").lower(), DISCLAIMER_PAYLOADS["en"])
