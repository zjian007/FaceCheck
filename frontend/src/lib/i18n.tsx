/**
 * Internationalization for FaceCheck — English + Simplified Chinese.
 *
 * A small custom i18n layer (no dependency): a flat message catalog, a
 * `LangProvider` context, and the `useI18n()` hook exposing `t()`.
 *
 * Language selection:
 *   - First visit: auto-detected from the browser (`navigator.language`).
 *   - The user can switch any time from the header; the choice is saved
 *     to localStorage and reused on the next visit.
 *
 * AI-generated text (the analysis reasoning, signal notes, recommendations
 * and the trend alert reason) is localized by the backend — the frontend
 * just sends the current `lang` with each /analyze and /disclaimer call.
 */
import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";

export type Lang = "en" | "zh";

const STORAGE_KEY = "facecheck_lang";

/* ------------------------------------------------------------------ */
/* Message catalog                                                     */
/* ------------------------------------------------------------------ */

const en: Record<string, string> = {
  // header / footer / shared
  "header.signIn": "Sign in",
  "header.signOut": "Sign out",
  "footer.tagline": "FaceCheck is a research prototype, not a medical device.",
  "footer.body":
    "Scores and alerts are informational only and are not a diagnosis. " +
    "Selfies are analyzed by Anthropic's Claude API in real time and are " +
    "not stored on our server — only your score, signal labels, and the " +
    "date are saved.",
  "common.loading": "Loading...",
  "common.backToCapture": "Back to capture",
  "notFound.title": "Page not found.",
  "notFound.back": "Go back home",
  "error.server": "Server error ({status}): {message}",
  "error.unknown": "Unknown error",

  // capture
  "capture.guestLead":
    "You're using FaceCheck as a guest — your result is shown once and not saved.",
  "capture.guestCreate": "Create a free account",
  "capture.guestOr": "or",
  "capture.guestSignin": "sign in",
  "capture.guestTrack": "to track your Health Risk Score over time.",
  "capture.takeSelfie": "Take selfie",
  "capture.analyzing": "Analyzing...",
  "capture.upload": "Upload photo",
  "capture.capture": "Capture",
  "capture.cancel": "Cancel",
  "capture.previewAlt": "Your selfie preview",
  "capture.privacyLead":
    "Your selfie is sent to Anthropic's Claude API for one-time analysis " +
    "and is not saved on our server.",
  "capture.privacyUser":
    "Only your score, signal labels, and the date are stored.",
  "capture.privacyGuest":
    "As a guest, nothing at all is stored — your result is shown once.",
  "capture.privacyFooter": "See the footer for details.",
  "capture.backfillTitle": "Add a past photo",
  "capture.backfillDesc":
    "Upload an older selfie and set the date it was taken to fill in your " +
    "history. One entry per day — re-uploading the same date replaces it.",
  "capture.backfillDateLabel": "Date taken",
  "capture.backfillChoose": "Choose past photo",
  "capture.backfillPickFirst": "Pick a date first, then choose the photo.",
  "capture.errorTitle": "Couldn't analyze the photo.",
  "capture.seeHistory": "See history →",
  "capture.makeupLabel": "I'm wearing makeup today",
  "capture.makeupHint":
    "Makeup can hide or fake signals — the analysis will be more cautious " +
    "and less certain.",
  "capture.tip":
    "Tip: face the camera in even lighting with a relaxed, neutral " +
    "expression — a smile can distort the reading.",

  // result
  "result.zoneGreen": "Healthy range",
  "result.zoneYellow": "Elevated",
  "result.zoneRed": "High — slow down",
  "result.alertInfo": "Info",
  "result.alertWarn": "Warning",
  "result.alertAlert": "Alert",
  "result.alertDisclaimer":
    "Supportive signal only — not a medical diagnosis. If symptoms persist " +
    "or worsen, please consult a healthcare professional.",
  "result.informational": "Informational only — not a medical diagnosis.",
  "result.why": "Why this score",
  "result.signals": "Signals",
  "result.noSignals": "No signals reported.",
  "result.recommendations": "Recommendations",
  "result.noRecommendations":
    "No specific recommendations — keep up your routine.",
  "result.viewHistory": "View history",
  "result.newPhoto": "New photo",
  "result.submittedAlt": "Submitted selfie",
  "result.caveatTitle": "Result may be less accurate",
  "result.caveatMakeup":
    "Makeup was detected in this photo — cosmetics can hide or fake " +
    "biomarker signals, so the score is less reliable than usual.",
  "result.caveatSmile":
    "A smile or non-neutral expression was detected — this can distort " +
    "biomarker readings, so the score is less reliable than usual.",
  "result.caveatBoth":
    "Both makeup and a smile were detected — both can affect the reading, " +
    "so the score is less reliable than usual.",

  // severity / priority badges
  "severity.mild": "mild",
  "severity.moderate": "moderate",
  "severity.severe": "severe",
  "priority.low": "low",
  "priority.medium": "medium",
  "priority.high": "high",

  // history
  "history.guestTitle": "History is saved to your account",
  "history.guestBody":
    "You're browsing as a guest, so check-ins aren't being saved. Create a " +
    "free account to track your Health Risk Score day-to-day and see your " +
    "trends and alerts.",
  "history.guestCreate": "Create a free account",
  "history.guestSignin": "Sign in",
  "history.loading": "Loading history...",
  "history.loadError": "Couldn't load history: {message}",
  "history.empty":
    "No check-ins yet. Take your first selfie to start your history.",
  "history.goToCapture": "Go to capture →",
  "history.last30": "Last 30 days",
  "history.chartLabel": "Health Risk Score",
  "history.sevenDayAvg": "7-day avg:",
  "history.risingStreak": "Rising streak:",
  "history.daysUnit": "{n} days",
  "history.signalsTooltip": "Signals: {list}",
  "history.entries": "Entries",
  "history.colDate": "Date",
  "history.colScore": "Score",
  "history.colSignals": "Top signals",

  // login
  "login.title": "Sign in to FaceCheck",
  "login.subtitle": "Welcome back. Enter your details to continue.",
  "login.email": "Email",
  "login.password": "Password",
  "login.submit": "Sign in",
  "login.submitting": "Signing in...",
  "login.noAccount": "Don't have an account?",
  "login.createOne": "Create one",
  "login.tryIt": "Just want to try it?",
  "login.continueGuest": "Continue as guest",
  "login.errBadCreds": "Incorrect email or password.",
  "login.errGeneric": "Couldn't sign in. Please try again.",

  // register
  "register.title": "Create your FaceCheck account",
  "register.subtitle":
    "Your scores and history are saved privately to your account.",
  "register.email": "Email",
  "register.password": "Password",
  "register.passwordHint": "At least 8 characters.",
  "register.confirm": "Confirm password",
  "register.submit": "Create account",
  "register.submitting": "Creating account...",
  "register.haveAccount": "Already have an account?",
  "register.signin": "Sign in",
  "register.tryIt": "Just want to try it?",
  "register.continueGuest": "Continue as guest",
  "register.errShort": "Password must be at least 8 characters.",
  "register.errMismatch": "The two passwords don't match.",
  "register.errTaken": "That email is already registered.",
  "register.errGeneric": "Couldn't create your account. Please try again.",

  // disclaimer
  "disclaimer.notDevice": "Not a medical device.",
  "disclaimer.modalTitle": "Before you continue",
  "disclaimer.medical": "Medical disclaimer",
  "disclaimer.privacy": "Privacy",
  "disclaimer.versionNote":
    "Policy version {version}. You can reopen this notice any time from the " +
    "footer.",
  "disclaimer.accept": "I understand — continue",
  "disclaimer.noticeLabel": "Notice.",
  "disclaimer.noticeFallback":
    "FaceCheck is a research prototype, not a medical device. Output is " +
    "informational only. Your selfie is sent to Anthropic's Claude API for " +
    "analysis and is not stored by our server.",
  "disclaimer.detailsSummary": "Medical & privacy details",
  "disclaimer.versionShort": "Policy version {version}.",
};

const zh: Record<string, string> = {
  // header / footer / shared
  "header.signIn": "登录",
  "header.signOut": "退出登录",
  "footer.tagline": "FaceCheck 是一个研究原型，并非医疗设备。",
  "footer.body":
    "分数和提醒仅供参考，不构成诊断。自拍由 Anthropic 的 Claude API 实时" +
    "分析，不会保存在我们的服务器上 —— 只保存你的分数、信号标签和日期。",
  "common.loading": "加载中…",
  "common.backToCapture": "返回拍照",
  "notFound.title": "页面未找到。",
  "notFound.back": "返回首页",
  "error.server": "服务器错误（{status}）：{message}",
  "error.unknown": "未知错误",

  // capture
  "capture.guestLead":
    "你正在以游客身份使用 FaceCheck —— 结果只显示一次，不会被保存。",
  "capture.guestCreate": "免费注册",
  "capture.guestOr": "或",
  "capture.guestSignin": "登录",
  "capture.guestTrack": "即可长期追踪你的健康风险分数。",
  "capture.takeSelfie": "拍摄自拍",
  "capture.analyzing": "分析中…",
  "capture.upload": "上传照片",
  "capture.capture": "拍摄",
  "capture.cancel": "取消",
  "capture.previewAlt": "你的自拍预览",
  "capture.privacyLead":
    "你的自拍会发送到 Anthropic 的 Claude API 进行一次性分析，不会保存在" +
    "我们的服务器上。",
  "capture.privacyUser": "只会存储你的分数、信号标签和日期。",
  "capture.privacyGuest": "作为游客，不会存储任何内容 —— 结果只显示一次。",
  "capture.privacyFooter": "详情请见页脚。",
  "capture.backfillTitle": "添加过去的照片",
  "capture.backfillDesc":
    "上传一张较早的自拍并设置拍摄日期，以补充你的历史记录。每天一条 —— " +
    "重新上传同一日期会覆盖原记录。",
  "capture.backfillDateLabel": "拍摄日期",
  "capture.backfillChoose": "选择过去的照片",
  "capture.backfillPickFirst": "请先选择日期，再选择照片。",
  "capture.errorTitle": "无法分析这张照片。",
  "capture.seeHistory": "查看历史 →",
  "capture.makeupLabel": "我今天化了妆",
  "capture.makeupHint": "化妆可能遮盖或伪造信号——分析会更谨慎，结果也更不确定。",
  "capture.tip":
    "小提示：正对镜头、光线均匀，并保持放松的中性表情——微笑会让结果失真。",

  // result
  "result.zoneGreen": "健康范围",
  "result.zoneYellow": "偏高",
  "result.zoneRed": "偏高 —— 注意休息",
  "result.alertInfo": "提示",
  "result.alertWarn": "警告",
  "result.alertAlert": "警报",
  "result.alertDisclaimer":
    "仅为辅助性信号 —— 不构成医学诊断。如果症状持续或加重，请咨询医疗" +
    "专业人员。",
  "result.informational": "仅供参考 —— 不构成医学诊断。",
  "result.why": "评分依据",
  "result.signals": "信号",
  "result.noSignals": "未发现信号。",
  "result.recommendations": "建议",
  "result.noRecommendations": "没有特别建议 —— 保持你的日常习惯即可。",
  "result.viewHistory": "查看历史",
  "result.newPhoto": "重新拍摄",
  "result.submittedAlt": "已提交的自拍",
  "result.caveatTitle": "结果可能不准确",
  "result.caveatMakeup":
    "图中检测到化妆——彩妆可能遮盖或伪造生物标志物信号，本次结果的可靠性较低。",
  "result.caveatSmile":
    "检测到微笑或非中性表情——这可能让生物标志物的读数失真，本次结果的可靠性较低。",
  "result.caveatBoth":
    "图中同时检测到化妆和微笑——两者都会影响读数，本次结果的可靠性较低。",

  // severity / priority badges
  "severity.mild": "轻度",
  "severity.moderate": "中度",
  "severity.severe": "重度",
  "priority.low": "低",
  "priority.medium": "中",
  "priority.high": "高",

  // history
  "history.guestTitle": "历史记录保存在你的账户中",
  "history.guestBody":
    "你正在以游客身份浏览，所以检查记录不会被保存。免费注册即可逐日追踪你的" +
    "健康风险分数，并查看趋势和提醒。",
  "history.guestCreate": "免费注册",
  "history.guestSignin": "登录",
  "history.loading": "正在加载历史…",
  "history.loadError": "无法加载历史：{message}",
  "history.empty": "还没有检查记录。拍摄你的第一张自拍，开始记录历史。",
  "history.goToCapture": "去拍照 →",
  "history.last30": "最近 30 天",
  "history.chartLabel": "健康风险分数",
  "history.sevenDayAvg": "7 天平均：",
  "history.risingStreak": "连续上升：",
  "history.daysUnit": "{n} 天",
  "history.signalsTooltip": "信号：{list}",
  "history.entries": "记录",
  "history.colDate": "日期",
  "history.colScore": "分数",
  "history.colSignals": "主要信号",

  // login
  "login.title": "登录 FaceCheck",
  "login.subtitle": "欢迎回来，请输入你的信息以继续。",
  "login.email": "邮箱",
  "login.password": "密码",
  "login.submit": "登录",
  "login.submitting": "正在登录…",
  "login.noAccount": "还没有账户？",
  "login.createOne": "注册一个",
  "login.tryIt": "只想试用一下？",
  "login.continueGuest": "以游客身份继续",
  "login.errBadCreds": "邮箱或密码不正确。",
  "login.errGeneric": "登录失败，请重试。",

  // register
  "register.title": "创建你的 FaceCheck 账户",
  "register.subtitle": "你的分数和历史会私密地保存在你的账户中。",
  "register.email": "邮箱",
  "register.password": "密码",
  "register.passwordHint": "至少 8 个字符。",
  "register.confirm": "确认密码",
  "register.submit": "创建账户",
  "register.submitting": "正在创建账户…",
  "register.haveAccount": "已经有账户了？",
  "register.signin": "登录",
  "register.tryIt": "只想试用一下？",
  "register.continueGuest": "以游客身份继续",
  "register.errShort": "密码至少需要 8 个字符。",
  "register.errMismatch": "两次输入的密码不一致。",
  "register.errTaken": "该邮箱已被注册。",
  "register.errGeneric": "创建账户失败，请重试。",

  // disclaimer
  "disclaimer.notDevice": "非医疗设备。",
  "disclaimer.modalTitle": "在你继续之前",
  "disclaimer.medical": "医疗免责声明",
  "disclaimer.privacy": "隐私",
  "disclaimer.versionNote":
    "政策版本 {version}。你可以随时从页脚重新打开此声明。",
  "disclaimer.accept": "我已了解 —— 继续",
  "disclaimer.noticeLabel": "注意。",
  "disclaimer.noticeFallback":
    "FaceCheck 是一个研究原型，并非医疗设备。输出仅供参考。你的自拍会发送到 " +
    "Anthropic 的 Claude API 进行分析，不会被我们的服务器存储。",
  "disclaimer.detailsSummary": "医疗与隐私详情",
  "disclaimer.versionShort": "政策版本 {version}。",
};

const messages: Record<Lang, Record<string, string>> = { en, zh };

/* ------------------------------------------------------------------ */
/* Closed-vocabulary label maps                                        */
/* The backend stores signal slugs and region/severity enums in        */
/* English; these maps render them for display in either language.     */
/* ------------------------------------------------------------------ */

const SIGNAL_LABELS: Record<Lang, Record<string, string>> = {
  en: {
    eye_redness: "Eye redness",
    ocular_fatigue: "Ocular fatigue",
    lid_heaviness: "Lid heaviness",
    eye_bags: "Eye bags",
    dark_circles: "Dark circles",
    periorbital_puffiness: "Periorbital puffiness",
    periorbital_hollowness: "Periorbital hollowness",
    cheek_pallor: "Cheek pallor",
    cheek_flushing: "Cheek flushing",
    cheek_sunkenness: "Cheek sunkenness",
    skin_dryness: "Skin dryness",
    skin_oiliness: "Skin oiliness",
    skin_texture_change: "Skin texture change",
    blemish_flareup: "Blemish flare-up",
    lip_pallor: "Lip pallor",
    lip_cyanosis_suggestive: "Lip cyanosis (suggestive)",
    lip_dryness: "Lip dryness",
    forehead_tension: "Forehead tension",
    jaw_swelling: "Jaw swelling",
    facial_asymmetry: "Facial asymmetry",
    image_quality_insufficient: "Image quality insufficient",
    placeholder: "Placeholder",
  },
  zh: {
    eye_redness: "眼睛发红",
    ocular_fatigue: "眼部疲劳",
    lid_heaviness: "眼睑沉重",
    eye_bags: "眼袋",
    dark_circles: "黑眼圈",
    periorbital_puffiness: "眼周浮肿",
    periorbital_hollowness: "眼窝凹陷",
    cheek_pallor: "脸颊苍白",
    cheek_flushing: "脸颊潮红",
    cheek_sunkenness: "脸颊凹陷",
    skin_dryness: "皮肤干燥",
    skin_oiliness: "皮肤出油",
    skin_texture_change: "肤质变化",
    blemish_flareup: "痘痘爆发",
    lip_pallor: "嘴唇苍白",
    lip_cyanosis_suggestive: "嘴唇发紫（疑似）",
    lip_dryness: "嘴唇干燥",
    forehead_tension: "额头紧绷",
    jaw_swelling: "下颌肿胀",
    facial_asymmetry: "面部不对称",
    image_quality_insufficient: "图像质量不足",
    placeholder: "占位",
  },
};

const REGION_LABELS: Record<Lang, Record<string, string>> = {
  en: {
    eyes: "Eyes",
    periorbital: "Periorbital",
    cheeks: "Cheeks",
    skin: "Skin",
    lips: "Lips",
    forehead: "Forehead",
    jaw: "Jaw",
    general: "General",
  },
  zh: {
    eyes: "眼睛",
    periorbital: "眼周",
    cheeks: "脸颊",
    skin: "皮肤",
    lips: "嘴唇",
    forehead: "额头",
    jaw: "下颌",
    general: "整体",
  },
};

/** Human-readable name for a closed-vocabulary signal slug. */
export function signalLabel(slug: string, lang: Lang): string {
  return SIGNAL_LABELS[lang][slug] ?? slug.replace(/_/g, " ");
}

/** Human-readable name for a facial-region enum value. */
export function regionLabel(region: string, lang: Lang): string {
  return REGION_LABELS[lang][region] ?? region;
}

/* ------------------------------------------------------------------ */
/* Provider + hook                                                     */
/* ------------------------------------------------------------------ */

function detectInitialLang(): Lang {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved === "en" || saved === "zh") return saved;
  } catch {
    /* localStorage unavailable — fall through to browser detection */
  }
  const nav = (navigator.language || "").toLowerCase();
  return nav.startsWith("zh") ? "zh" : "en";
}

export type Translate = (
  key: string,
  params?: Record<string, string | number>,
) => string;

interface I18nState {
  lang: Lang;
  setLang: (l: Lang) => void;
  t: Translate;
}

const I18nContext = createContext<I18nState | undefined>(undefined);

export function LangProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(detectInitialLang);

  // Keep the document language in sync (accessibility + correct font shaping).
  useEffect(() => {
    document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
  }, [lang]);

  function setLang(next: Lang): void {
    setLangState(next);
    try {
      localStorage.setItem(STORAGE_KEY, next);
    } catch {
      /* ignore — a non-persistent session is still usable */
    }
  }

  function t(key: string, params?: Record<string, string | number>): string {
    let s = messages[lang][key] ?? messages.en[key] ?? key;
    if (params) {
      for (const [k, v] of Object.entries(params)) {
        s = s.split(`{${k}}`).join(String(v));
      }
    }
    return s;
  }

  return (
    <I18nContext.Provider value={{ lang, setLang, t }}>
      {children}
    </I18nContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useI18n(): I18nState {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error("useI18n must be used within <LangProvider>");
  return ctx;
}
