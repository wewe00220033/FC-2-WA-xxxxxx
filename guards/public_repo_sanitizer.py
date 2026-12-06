# -*- coding: utf-8 -*-
"""Surgical Public Repo Sanitizer (Shield -> Redact -> Restore) without breaking operational IDs."""

from __future__ import annotations

import json
import pathlib
import re
from typing import Any, NamedTuple

# Identifiers & domain constants that MUST NEVER be corrupted during redaction.
# Note: hex hash protection explicitly excludes hyphen/underscore-prefixed API tokens like sk-... / sk-or-v1-...
SHIELD_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\bchat_\d+\b"),
    re.compile(r"\bWA-\d{4,}\b"),
    re.compile(r"\bDEC-\d{2,}\b"),
    re.compile(r"\b(?:g|SK|FCT)-\d{3,6}\b|\bg_\d{3}\b"),
    re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?)?\b"),
    re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:K|M|B)\b", re.IGNORECASE),
    re.compile(r"\b(?:FC\s*2\d|EA\s*FC|FUT\s*\d*|PS[345]|PlayStation\s*[345]?|Xbox(?:\s*(?:One|Series))?)\b", re.IGNORECASE),
    re.compile(r"\bv\d+\.\d+(?:\.\d+)?\b"),
    re.compile(r"(?<![A-Za-z0-9_-])(?=[0-9a-f]*[a-f])[0-9a-f]{7,64}(?![A-Za-z0-9_-])"),
]

_LOCAL_PATH_RE = re.compile(r"(?i)(?:[A-Z]:[\\/]|/(?:Users|home)/)[^\s`\"'<>\]\)]+")


def scrub_local_paths(text: str) -> str:
    """Replace absolute local machine paths (C:\\..., D:/..., /home/..., /Users/...) with a public-safe marker."""
    return _LOCAL_PATH_RE.sub("[REDACTED_LOCAL_PATH]", str(text or ""))


_YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
_YEAR_PRICE_BEFORE_RE = re.compile(
    r"(?:"
    r"(?<![\w\u0621-\u064A])(?:و?ب[\sـ]*|و?بسعر\s+|و?التجاري\s+عندي\s+|سعره?\s+|سعر\s+)"
    r"|(?:(?<![\w\u0621-\u064A])و?(?:FULL(?:\s+(?:ULTIMATE|Account))?|PRIM(?:ARY)?(?:\s+Account)?|SEC(?:ONDARY)?(?:\s+Account)?|(?:Standard|Ultimate|Deluxe)\s+Edition|STANDARD|ULTIMATE|فول(?:\s+اكونت)?|برايمري|سكندري|ستاندر|التيمت|ألتيمت|التميت)(?:\s*\(\s*(?:\x00SH\d+LD\x00|PS[45])\s*\)|\s+ps[45])?\s*(?:[:=—\-\|]\s*|\s+)[*_`~]*)"
    r"|(?:(?<![\w\u0621-\u064A])(?:و?ب[\sـ]*|و?بسعر\s+|و?التجاري\s+عندي\s+|سعره?\s+|سعر\s+)"
    r"[^\n.،;]{1,32}?(?:أو|او|و|/|،|,|-|–|إلى|الى|لي|ل|حتى|لحد)\s*)"
    r")$",
    re.IGNORECASE,
)
_YEAR_CURRENCY_AFTER_RE = re.compile(
    r"^\s*(?:جنيه(?:اً|ا|ات)?|ج\.?\s*م\.?|ج(?![A-Za-z\u0621-\u064A])|"
    r"EGP|L\.?\s*E\.?|USD|USDT|EUR|GBP|دولار(?:ات)?|يورو|استرليني|"
    r"SAR|AED|KWD|QAR|OMR|BHD|"
    r"ر\.?\s*س\.?|ريال|درهم|د\.?\s*إ\.?|دينار|د\.?\s*ك\.?|ر\.?\s*ق\.?|ر\.?\s*ع\.?|\$|£|€|💵)(?![\w\u0621-\u064A])",
    re.IGNORECASE,
)

_FB_PUBLIC_SECTIONS = (
    "pages|groups|watch|share|events|photo\\.php|reel|videos?|hashtag|"
    "permalink|story\\.php|marketplace|login|help|p/|biz/|search"
)

_DIGIT = r"[0-9\u0660-\u0669]"
_NONZERO_DIGIT = r"[1-9\u0661-\u0669]"
_NO_MORE_NUM = rf"(?![0-9\u0660-\u0669]|[,.\u066b\u066c]{_DIGIT})"
_THOUSANDS_NUM = rf"{_DIGIT}{{1,3}}(?:[,،\u066b\u066c]{_DIGIT}{{3}})+"
_CASH_THOUSANDS = rf"{_NONZERO_DIGIT}{_DIGIT}{{0,2}}[,،\u066b\u066c]{_DIGIT}{{3}}"
_PRICE_NUM = rf"(?:{_THOUSANDS_NUM}|{_DIGIT}{{3,5}})"
_EXPLICIT_PRICE_NUM = rf"(?:{_CASH_THOUSANDS}|{_NONZERO_DIGIT}{_DIGIT}{{1,4}}(?:[.\u066b]{_DIGIT}{{1,2}})?){_NO_MORE_NUM}"
_SPACE_THOUSANDS = rf"{_NONZERO_DIGIT}[ \t]{_DIGIT}{{3}}{_NO_MORE_NUM}"
_TIER_PRICE_NUM = rf"(?:{_CASH_THOUSANDS}|{_NONZERO_DIGIT}{_DIGIT}{{2,4}}(?:[.\u066b]{_DIGIT}{{1,2}})?){_NO_MORE_NUM}"
_MD_WRAP = r"[*_`~]*"
_RANK_NUM = r"[1-8\u0661-\u0668]"
_SHIELD_PLAT = r"(?:\s*(?:\x00SH\d+LD\x00|[pPsS]{2}[45](?:[,/][45])?|[,/45]))+"

_NON_PRICE_SUFFIX = (
    r"(?:%|٪|[KkMmBb]\b|الف\b|ألف\b|آلاف\b|الاف\b|مليون\b|ملايين\b|"
    r"(?:أيقونة\s+)?(?:(?:FUT|FC|UT)\s+)?(?:كوين(?:ز)?|(?i:coins?\b)|(?i:ut\b))|"
    r"نقط[ةه]?\b|نقاط\b|(?i:pts\b|points?\b|backup\s*codes?|codes?|items?|players?|cards?|ranks?|wins?|matches?|fps\b|hz\b)|ماتش|مبارا[ةه]\b|مباريات\b|فوز\b|وين\b|فريم(?:ات)?\b|"
    r"(?i:OVR\b)|اوفر\b|أوفر\b|ريت\b|(?i:rating\b)|"
    r"ميجا\b|جيجا\b|تيرا\b|فيفا\s*بوينت\b|(?i:fut\s*points?\b|fc\s*points?\b)|بوينت\b|"
    r"ساع[ةه]\b|ساعات\b|دقيق[ةه]\b|ثاني[ةه]\b|درج[ةه]\b|يوم\b|ايام\b|أيام\b|شهر\b|سن[ةه]\b|"
    r"متر\b|كيلو\b|جرام\b|مر[ةه]\b|طلب(?:ات)?\b|"
    r"عميل\b|عملاء\b|موظف(?:ين)?\b|مستخدم(?:ين)?\b|تاجر\b|تجار\b|صاحب\b|مشترك(?:ين)?\b|لاعب(?:ين)?\b|"
    r"صور[ةه]?\b|فويس\b|رسا(?:ل[ةه]|ئل)\b|متابع(?:ين)?\b|(?:اكونت|أكونت|حساب)(?:ات)?\b)"
)
_NON_PRICE_BEFORE_RE = re.compile(
    r"(?:\d+\s*(?:في|ف|×|\*|[xX])\s*\d+\s*|"
    r"(?:ريت|اوفر|أوفر|rating)\s*\d{2}\s*|"
    r"(?:يبدأ|يبدا|ينتهي|اخره|آخره|كود|سيريال)\s*)$",
    re.IGNORECASE,
)

_CURRENCY_SUFFIX = (
    r"(?:جنيه(?:اً|ا|ات)?|ج\.?\s*م\.?|EGP|L\.?\s*E\.?|"
    r"USD|USDT|دولار(?:ات)?|يورو|EUR|استرليني|GBP|\$|£|€|"
    r"ر\.?\s*س\.?|ريال(?:\s*سعودي)?|SAR|درهم(?:\s*إماراتي|\s*اماراتي)?|AED|د\.?\s*إ\.?|"
    r"دينار(?:\s*كويتي)?|KWD|د\.?\s*ك\.?|QAR|ر\.?\s*ق\.?|OMR|ر\.?\s*ع\.?|BHD|💵)"
)
_SHORT_J_AMOUNT = rf"(?:{_THOUSANDS_NUM}|{_DIGIT}{{1,5}}(?:[.\u066b]{_DIGIT}{{1,3}})?)"

_TAG_STRIP_RE = re.compile(
    r"\[\s*<citation\b[^>]*>.*?</citation>\s*\]"
    r"|<citation\b[^>]*>.*?</citation>"
    r"|<RelatedSearchTerms\b[^>]*>.*?</RelatedSearchTerms>"
    r"|<suggestions\b[^>]*>.*?</suggestions>"
    r"|<(?:Cite|Link)\b[^>]*/>"
    r"|<(?:Cite|Link)\b[^>]*>.*?</(?:Cite|Link)>"
    r"|\[citation\b[^\]]*\].*?\[/citation\]"
    r"|\[citation\b[^\]]*(?:\]\s*</citation>|\]\s*>?)"
    r"|(?:\(\s*)?\[{1,2}\s*/?\s*(?:citation|cite|src)\b[^\]]*(?:\]{1,2}|>)\s*\)?"
    r"|(?<=[^\s:,\[\{])\[\](?=\s*[.،!؟])|(?<=\s)\[\](?=[.،!؟])"
    r"|</?(?:badge|AsyncImage|row|col|card|metric|citation|box|divider|text|button|icon|title|caption|grid|grid-item|Cite|Link|RelatedSearchTerms|suggestions)\b[^>]*>",
    re.IGNORECASE | re.DOTALL,
)

_NID_D = r"[0-9\u0660-\u0669\u06F0-\u06F9]"
_NID_START = r"[23\u0662\u0663\u06F2\u06F3]"
_NID_ZW = r"[\u0640\u200b-\u200f\ufeff\u202a-\u202e\u2060-\u2069]*"
_NID_ZWD = rf"{_NID_ZW}{_NID_D}"
_NID_SEP = rf"{_NID_ZW}[-.\s/]{_NID_ZW}"
_NID_PATTERN = re.compile(
    rf"(?<!{_NID_D}){_NID_START}(?:"
    rf"(?:{_NID_ZWD}){{13}}"
    rf"|(?:{_NID_ZWD}){{6}}{_NID_SEP}(?:{_NID_ZWD}){{7}}"
    rf"|(?:{_NID_ZWD}){{7}}{_NID_SEP}(?:{_NID_ZWD}){{6}}"
    rf"|{_NID_SEP}(?:{_NID_ZWD}){{6}}{_NID_SEP}(?:{_NID_ZWD}){{7}}"
    rf"|(?:{_NID_ZWD}){{2}}{_NID_SEP}(?:{_NID_ZWD}){{4}}{_NID_SEP}(?:{_NID_ZWD}){{7}}"
    rf"|(?:{_NID_ZWD}){{3}}{_NID_SEP}(?:{_NID_ZWD}){{4}}{_NID_SEP}(?:{_NID_ZWD}){{6}}"
    rf"|(?:{_NID_ZWD}){{2}}{_NID_SEP}(?:{_NID_ZWD}){{4}}{_NID_SEP}(?:{_NID_ZWD}){{4}}{_NID_SEP}(?:{_NID_ZWD}){{3}}"
    rf"|(?:{_NID_ZWD}){{3}}{_NID_SEP}(?:{_NID_ZWD}){{4}}{_NID_SEP}(?:{_NID_ZWD}){{4}}{_NID_SEP}(?:{_NID_ZWD}){{2}}"
    rf"|(?:{_NID_ZWD}){{2}}{_NID_SEP}(?:{_NID_ZWD}){{4}}{_NID_SEP}(?:{_NID_ZWD}){{3}}{_NID_SEP}(?:{_NID_ZWD}){{4}}"
    rf")(?!{_NID_D})"
)

DEFAULT_SCRUB_SECRET_RULES: frozenset[str] = frozenset({"citation_tag", "national_id", "token", "credential"})


def scrub_national_ids_and_secrets(text: str) -> str:
    """Single-source sanitizer helper for removing NIDs (including BiDi/Tatweel/dot/slash), API tokens, credentials, and LLM tags."""
    cleaned, _ = sanitize_public_text(text, rules=DEFAULT_SCRUB_SECRET_RULES)
    return cleaned

REDACT_RULES: list[tuple[str, re.Pattern[str], str]] = [
    ("citation_tag", _TAG_STRIP_RE, ""),
    ("facebook_link", re.compile(rf"https?://(?:www\.|m\.)?(?:facebook|fb)\.com/(?!(?:{_FB_PUBLIC_SECTIONS}))[^\s\"'<>]+", re.IGNORECASE), "[REDACTED_SOCIAL_LINK]"),
    ("national_id", _NID_PATTERN, "[REDACTED_NATIONAL_ID]"),
    (
        "token",
        re.compile(
            r"(?<![A-Za-z0-9_-])(?:"
            r"sk-(?:or-v1-)?[A-Za-z0-9_-]{8,}"
            r"|AIza[0-9A-Za-z_-]{20,}"
            r"|gh[pousr]_[A-Za-z0-9]{16,}"
            r"|github_pat_[A-Za-z0-9_]{20,}"
            r"|\d{8,11}:AA[A-Za-z0-9_-]{25,}"
            r")(?![A-Za-z0-9_-])"
        ),
        "[REDACTED_TOKEN]",
    ),
    ("email", re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@(?!s\.whatsapp\.net\b|g\.us\b|lid\b)[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?![A-Za-z0-9.-])", re.IGNORECASE), "[REDACTED_EMAIL]"),
    ("credential", re.compile(r"(\b(?:password|passwd|pwd|pass)\b\s*[:=]\s*)(?!\[REDACTED_)[^\s,;#\"'<>]{3,}|((?:باسورد|الباسورد|كلمة\s*السر)\s*[:=]\s*)(?!\[REDACTED_)[^\s,;#\"'<>]{3,}", re.IGNORECASE), "[REDACTED_CREDENTIAL]"),
    ("phone_mention", re.compile(r"(?<!\w)@20\d{9,13}(?!\w)"), "[REDACTED_PHONE]"),
    ("egy_mobile", re.compile(r"(?<!\w)(?:\+?20[\s\-]?)?0?1[0125][\d\-\s]{8,10}(?!\w)"), "[REDACTED_PHONE]"),
    (
        "cash_price",
        re.compile(
            rf"(?<![A-Za-z0-9_.\d])(?:{_DIGIT}[0-9\u0660-\u0669,.\u066b\u066c]*\s*{_CURRENCY_SUFFIX}(?![\w\u0621-\u064A])"
            rf"|{_SHORT_J_AMOUNT}\s*ج(?![A-Za-z\u0621-\u064A0-9]))",
            re.IGNORECASE,
        ),
        "[REDACTED_PRICE]",
    ),
    (
        "cash_price_prefix",
        re.compile(
            rf"(?:(?:\$|£|€|💵|🦈(?=\s*{_TIER_PRICE_NUM}))\s*{_DIGIT}[0-9\u0660-\u0669,]*(?:[.\u066b]{_DIGIT}+)?"
            rf"|\b(?:EGP|USD|USDT|EUR|GBP|LE|SAR|AED|KWD|QAR|OMR|BHD|جنيه|دولار|يورو|ريال|ر\.?\s*س\.?|درهم|د\.?\s*ك\.?)\s*[:=]?\s*{_DIGIT}[0-9\u0660-\u0669,]*(?:[.\u066b]{_DIGIT}+)?"
            rf"|(?:ج\.?\s*م\.?|EGP|L\.?\s*E\.?|جنيه)\s+(?:PS[45]?|PC|XBOX)\s+[:=]?\s*{_TIER_PRICE_NUM})"
            rf"(?!\s*[KkMm]\b)",
            re.IGNORECASE,
        ),
        "[REDACTED_PRICE]",
    ),
    (
        "colloquial_cash_price",
        re.compile(
            rf"(?<![\w\u0621-\u064A])(و?ب?(?:الأسعار|الاسعار|أسعار|اسعار|سعر(?:ه|ها|هم)?)(?:[^\n.!؟]{{0,45}}?)(?:\s+(?:من|بين|زي|مثل|بقيم)\s*\(?|\s+السوق\s+\(){_MD_WRAP}){_EXPLICIT_PRICE_NUM}(?!{_MD_WRAP}\s*\(?{_NON_PRICE_SUFFIX})(?!(?:{_MD_WRAP}[ \t]+(?:إلى|الى|لي|لـ?|حتى|لحد|-|–|و)[ \t]*{_MD_WRAP}{_EXPLICIT_PRICE_NUM}){_MD_WRAP}[ \t]*\(?{_NON_PRICE_SUFFIX})(?={_MD_WRAP}[ \t]+(?:إلى|الى|لي|لـ?|حتى|لحد|-|–|و)[ \t]*{_MD_WRAP}(?:{_EXPLICIT_PRICE_NUM}|\[REDACTED_PRICE\]))"
            rf"|(?<![\w\u0621-\u064A])((?:من|بين)\s+{_MD_WRAP}){_EXPLICIT_PRICE_NUM}(?!{_MD_WRAP}\s*\(?{_NON_PRICE_SUFFIX})(?!(?:{_MD_WRAP}[ \t]+(?:إلى|الى|لي|لـ?|حتى|لحد|-|–|و)[ \t]*{_MD_WRAP}{_EXPLICIT_PRICE_NUM}){_MD_WRAP}[ \t]*\(?{_NON_PRICE_SUFFIX})(?={_MD_WRAP}[ \t]+(?:إلى|الى|لي|لـ?|حتى|لحد|-|–|و)[ \t]*{_MD_WRAP}(?:{_EXPLICIT_PRICE_NUM}|\[REDACTED_PRICE\]))"
            rf"|(?<![\w\u0621-\u064A])((?:و?ب?(?:الأسعار|الاسعار|بسعر|سعر(?:ه|ها|هم)?|السعر(?:\s+(?:الظاهر|المعروض))?|مع\s+السعر|مقابل\s+مبلغ|بمبلغ|مبلغ))(?:\s+(?:الظاهر|ظاهر|المعروض|معروض|القديم|الجديد|فوري|عادي))?\s*[:=]?\s*{_MD_WRAP}|(?i:(?<!Total\s)(?<!Start\s)(?<!Starting\s)(?<!Buy\sNow\s)(?<!Bid\s)(?<!Max\s)(?<!Min\s)\bPrice\s*[:=]\s*{_MD_WRAP})|(?:بسعر|والسعر|سعر)\s+(?:الظاهر|ظاهر|المعروض|معروض|القديم|الجديد|فوري|عادي)\s*[:=]?\s*{_MD_WRAP})(?:{_SPACE_THOUSANDS}|{_EXPLICIT_PRICE_NUM})(?!{_MD_WRAP}\s*\(?{_NON_PRICE_SUFFIX})"
            rf"|(?<![\w\u0621-\u064A])((?:و?بسعر\s+|و?التجاري\s+عندي\s+|و?بـ\s*)[\"']?{_MD_WRAP})(?:{_SPACE_THOUSANDS}|{_EXPLICIT_PRICE_NUM})(?!{_MD_WRAP}\s*\(?{_NON_PRICE_SUFFIX})"
            rf"|(?<![\w\u0621-\u064A])(و?ب[\sـ]*{_MD_WRAP})(?:{_SPACE_THOUSANDS}|{_EXPLICIT_PRICE_NUM})(?!{_MD_WRAP}\s*\(?{_NON_PRICE_SUFFIX})"
            rf"|(?<![\w\u0621-\u064A])((?:(?:اسعار|أسعار)\s+{_RANK_NUM}|(?:(?i:Rank)|رانك)\s+{_RANK_NUM})(?:\s*(?:يخدو|[:=\-–—|])\s*|\s+){_MD_WRAP}){_TIER_PRICE_NUM}(?!{_MD_WRAP}\s*\(?{_NON_PRICE_SUFFIX})"
            rf"|(?<![\w\u0621-\u064A])(و?(?:(?:\x00SH\d+LD\x00[:\s]+)?(?:فئة\s+|الفئة\s+(?:الأولى|الثانية|الثالثة|الرابعة)\s*\|?\s*)?(?i:(?:FULL(?:\s+(?:ULTIMATE|Account))?|PRIM(?:ARY)?(?:\s+Account)?|SEC(?:ONDARY)?(?:\s+Account)?|STANDARD(?:\s+Edition)?|ULTIMATE(?:\s+Edition)?|DELUXE(?:\s+Edition)?)|Xbox\s*\d{{2}}\s*:\s*(?:Standard|Ultimate)\s+Edition)|فول(?:\s+اكونت)?|برايمري|سكندري|ستاندر|التيمت|ألتيمت|التميت)(?:{_SHIELD_PLAT}|\s+(?:على|علي)\s+\x00SH\d+LD\x00|\s*\(\s*(?:\x00SH\d+LD\x00|PS[45]|Primary|Secondary)\s*\)|\s*-\s*(?:PRIM|SEC|FULL)(?:\s+Account)?)*(?:\s*\|\s*|\s*[:=—\-]\s*|\s+){_MD_WRAP}){_TIER_PRICE_NUM}(?!{_MD_WRAP}\s*\(?{_NON_PRICE_SUFFIX})(?![ \t]+\d{{3,4}}\b)"
            rf"|(?<![\w\u0621-\u064A]){_TIER_PRICE_NUM}(?={_MD_WRAP}[ \t]+(?:برايمري|سكندري|فول\b|ستاندر|التيمت|ألتيمت|التميت|(?i:Primary|Secondary|Ultimate)\b))"
        ),
        "[REDACTED_PRICE]",
    ),
]

_CONJOINED_PRICE_RE = re.compile(
    rf"(\[REDACTED_PRICE\][\"']?{_MD_WRAP}[ \t]*(?:أو|او|و|/|،|,|-|–|إلى|الى|لي|لـ?|حتى|لحد)[ \t]*{_MD_WRAP})(?:{_SPACE_THOUSANDS}|{_EXPLICIT_PRICE_NUM})(?!{_MD_WRAP}[ \t]*\(?{_NON_PRICE_SUFFIX})"
    rf"|(\[REDACTED_PRICE\]{_MD_WRAP}(?:[ \t]+[^\n.،;]{{1,25}})?[،,][ \t]*و[ \t]*{_MD_WRAP}){_EXPLICIT_PRICE_NUM}(?!{_MD_WRAP}[ \t]*\(?{_NON_PRICE_SUFFIX})"
)
_REV_CONJOINED_PRICE_RE = re.compile(
    rf"(?<![\w\u0621-\u064A])(\(?{_MD_WRAP}){_EXPLICIT_PRICE_NUM}(?!{_MD_WRAP}[ \t]*\(?{_NON_PRICE_SUFFIX})(?={_MD_WRAP}[ \t]*(?:أو|او|و|/|،|,|-|–|—|إلى|الى|لي|لـ?|حتى|لحد)[ \t]*{_MD_WRAP}\[REDACTED_PRICE\])"
)
_LEFTOVER_DEC_PRICE_RE = re.compile(rf"\[REDACTED_PRICE\][.\u066b]{_DIGIT}{{1,2}}\b")

DEFAULT_CLOSED_LEGACY_ALLOWED_RULES: frozenset[str] = frozenset(
    {
        "email",
        "phone_mention",
        "egy_mobile",
        "credential",
        "facebook_link",
    }
)
DEFAULT_PUBLIC_REDACTION_RULES: frozenset[str] = frozenset(
    rule_id for rule_id, _, _ in REDACT_RULES if rule_id not in DEFAULT_CLOSED_LEGACY_ALLOWED_RULES
)
DEFAULT_LIVE_BOT_RULES: frozenset[str] = frozenset({"citation_tag", "national_id", "token", "credential"})


def active_live_bot_rules(root: str | pathlib.Path | None = None) -> set[str]:
    """Rules for live customer Telegram messages: strip tokens/NIDs/control tags without redacting receipt numbers."""
    _ = root
    return set(DEFAULT_LIVE_BOT_RULES)


def active_public_rules(root: str | pathlib.Path | None = None) -> set[str]:
    """Resolve active public repo redaction rule IDs from `config/settings.json -> guards`."""
    if root is None:
        return set(DEFAULT_PUBLIC_REDACTION_RULES)
    cfg_path = pathlib.Path(root).resolve() / "config" / "settings.json"
    if not cfg_path.is_file():
        return set(DEFAULT_PUBLIC_REDACTION_RULES)
    try:
        data = json.loads(cfg_path.read_text(encoding="utf-8"))
        guards = data.get("guards", {}) if isinstance(data, dict) else {}
    except Exception:
        return set(DEFAULT_PUBLIC_REDACTION_RULES)
    configured = guards.get("public_redaction_rules")
    allowed = set(str(x) for x in (guards.get("closed_legacy_allowed_rules") or DEFAULT_CLOSED_LEGACY_ALLOWED_RULES))
    allow_public_prices = bool(guards.get("allow_public_business_prices", False))
    redact_hist_prices = bool(guards.get("redact_historical_transcript_cash_prices", True))
    if isinstance(configured, list) and configured:
        base = {str(x) for x in configured}
    else:
        base = {rule_id for rule_id, _, _ in REDACT_RULES}
    if allow_public_prices and not redact_hist_prices:
        base -= {"cash_price", "cash_price_prefix", "colloquial_cash_price"}
    return {r for r in base if r not in allowed}


class SanitizeHit(NamedTuple):
    rule_id: str
    start: int
    sample_redacted: str


def _shield(text: str) -> tuple[str, list[str]]:
    held: list[str] = []

    def _keep(m: re.Match[str]) -> str:
        held.append(m.group(0))
        return f"\x00SH{len(held) - 1}LD\x00"

    out = text
    for rx in SHIELD_PATTERNS:
        out = rx.sub(_keep, out)

    def _keep_year(m: re.Match[str]) -> str:
        before = out[max(0, m.start() - 40) : m.start()]
        after = out[m.end() : min(len(out), m.end() + 28)]
        if _YEAR_PRICE_BEFORE_RE.search(before) or _YEAR_CURRENCY_AFTER_RE.search(after):
            return m.group(0)
        held.append(m.group(0))
        return f"\x00SH{len(held) - 1}LD\x00"

    out = _YEAR_RE.sub(_keep_year, out)
    return out, held


def _unshield(text: str, held: list[str]) -> str:
    return re.sub(r"\x00SH(\d+)LD\x00", lambda m: held[int(m.group(1))] if int(m.group(1)) < len(held) else m.group(0), text)


def _apply_rule(rule_id: str, rx: re.Pattern[str], repl: str, text: str) -> tuple[str, list[SanitizeHit]]:
    hits: list[SanitizeHit] = []
    if rule_id in {"credential", "colloquial_cash_price"}:

        def _crepl(m: re.Match[str]) -> str:
            if rule_id == "colloquial_cash_price":
                before_ctx = text[max(0, m.start() - 28) : m.start()]
                if _NON_PRICE_BEFORE_RE.search(before_ctx):
                    return m.group(0)
                hits.append(SanitizeHit(rule_id=rule_id, start=m.start(), sample_redacted=repl))
                prefix = next((g for g in m.groups() if g is not None), "")
                return prefix + "[REDACTED_PRICE]"
            hits.append(SanitizeHit(rule_id=rule_id, start=m.start(), sample_redacted=repl))
            prefix = m.group(1) or m.group(2) or ""
            return prefix + "[REDACTED_CREDENTIAL]"

        subbed = rx.sub(_crepl, text)
        if rule_id == "colloquial_cash_price":
            subbed = _LEFTOVER_DEC_PRICE_RE.sub("[REDACTED_PRICE]", subbed)
            for _ in range(8):
                prev = subbed

                def _rev_repl(m: re.Match[str]) -> str:
                    hits.append(SanitizeHit(rule_id=rule_id, start=m.start(), sample_redacted=repl))
                    return (m.group(1) or "") + "[REDACTED_PRICE]"

                subbed = _REV_CONJOINED_PRICE_RE.sub(_rev_repl, subbed)

                def _conj_repl(m: re.Match[str]) -> str:
                    hits.append(SanitizeHit(rule_id=rule_id, start=m.start(), sample_redacted=repl))
                    conj_prefix = next((g for g in m.groups() if g is not None), "")
                    return conj_prefix + "[REDACTED_PRICE]"

                subbed = _CONJOINED_PRICE_RE.sub(_conj_repl, subbed)
                if subbed == prev:
                    break
        return subbed, hits

    for m in rx.finditer(text):
        hits.append(SanitizeHit(rule_id=rule_id, start=m.start(), sample_redacted=repl or "[STRIPPED]"))
    out, _ = rx.subn(repl, text)
    return out, hits


def sanitize_public_text(text: str, *, rules: set[str] | frozenset[str] | None = None) -> tuple[str, list[SanitizeHit]]:
    """Shield operational identifiers first, then redact selected rules (default: all), then restore."""
    if not text:
        return "", []
    active = None if rules is None else set(rules)
    shielded, held = _shield(text)
    hits: list[SanitizeHit] = []
    cur = shielded
    for rule_id, rx, repl in REDACT_RULES:
        if active is not None and rule_id not in active:
            continue
        cur, rule_hits = _apply_rule(rule_id, rx, repl, cur)
        hits.extend(rule_hits)
    cur = re.sub(r"\n{3,}", "\n\n", cur)
    return _unshield(cur, held), hits


def _sanitize_json_tree(
    node: Any,
    *,
    rules: set[str],
    hits_acc: list[SanitizeHit],
    sanitize_keys: bool = False,
) -> Any:
    if isinstance(node, str):
        cleaned, hits = sanitize_public_text(node, rules=rules)
        hits_acc.extend(hits)
        return cleaned
    if isinstance(node, list):
        return [_sanitize_json_tree(x, rules=rules, hits_acc=hits_acc, sanitize_keys=sanitize_keys) for x in node]
    if isinstance(node, dict):
        out_d: dict[Any, Any] = {}
        for k, v in node.items():
            clean_k = (
                _sanitize_json_tree(k, rules=rules, hits_acc=hits_acc, sanitize_keys=False)
                if (sanitize_keys and isinstance(k, str))
                else k
            )
            clean_v = _sanitize_json_tree(v, rules=rules, hits_acc=hits_acc, sanitize_keys=(sanitize_keys or k == "by_nickname"))
            if isinstance(clean_k, str) and clean_k in out_d and isinstance(out_d[clean_k], list) and isinstance(clean_v, list):
                for item in clean_v:
                    if item not in out_d[clean_k]:
                        out_d[clean_k].append(item)
            else:
                out_d[clean_k] = clean_v
        return out_d
    return node


def sanitize_public_archive_files(root: str | pathlib.Path, *, apply: bool = False) -> dict[str, object]:
    """Scan (and optionally sanitize) `archive/transcripts/*.md`, `archive/knowledge/*.json`, `archive/profiles/**`, and `archive/shards/*.jsonl.gz`."""
    import gzip

    root_path = pathlib.Path(root).resolve()
    rules = active_public_rules(root_path)
    hard_secret_rules = frozenset({"citation_tag", "national_id", "token"})
    targets: list[pathlib.Path] = []
    t_dir = root_path / "archive" / "transcripts"
    k_dir = root_path / "archive" / "knowledge"
    if t_dir.is_dir():
        targets.extend(sorted(t_dir.glob("*.md")))
    if k_dir.is_dir():
        targets.extend(sorted(k_dir.glob("*.json")))

    findings: list[dict[str, object]] = []
    modified_files: list[str] = []
    for fp in targets:
        raw = fp.read_text(encoding="utf-8")
        rel = fp.relative_to(root_path).as_posix()
        if fp.suffix.lower() == ".json":
            try:
                parsed = json.loads(raw)
            except Exception:
                cleaned, hits = sanitize_public_text(raw, rules=rules)
                if hits or cleaned != raw:
                    findings.append({"file": rel, "hits": len(hits), "rules": sorted({h.rule_id for h in hits})})
                    if apply and cleaned != raw:
                        fp.write_text(cleaned, encoding="utf-8")
                        modified_files.append(rel)
                continue
            j_hits: list[SanitizeHit] = []
            cleaned_obj = _sanitize_json_tree(parsed, rules=rules, hits_acc=j_hits)
            if j_hits:
                findings.append({"file": rel, "hits": len(j_hits), "rules": sorted({h.rule_id for h in j_hits})})
                if apply:
                    fp.write_text(json.dumps(cleaned_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                    modified_files.append(rel)
            continue

        cleaned, hits = sanitize_public_text(raw, rules=rules)
        if hits or cleaned != raw:
            findings.append({"file": rel, "hits": len(hits), "rules": sorted({h.rule_id for h in hits})})
            if apply and cleaned != raw:
                fp.write_text(cleaned, encoding="utf-8")
                modified_files.append(rel)

    # Extra hard-secret, National ID & public price hygiene check across dual profiles & shards (never strips legacy closed phones)
    scanned_extra = 0
    raw_prof_dir = root_path / "archive" / "profiles" / "raw"
    smart_prof_dir = root_path / "archive" / "profiles" / "smart"
    idx_prof_file = root_path / "archive" / "profiles" / "identity_index.json"
    prof_public_rules = set(hard_secret_rules) | (set(rules) & {"cash_price", "cash_price_prefix", "colloquial_cash_price"})

    if raw_prof_dir.is_dir():
        for fp in sorted(raw_prof_dir.glob("*.json")):
            scanned_extra += 1
            raw = fp.read_text(encoding="utf-8")
            rel = fp.relative_to(root_path).as_posix()
            _, p_hits = sanitize_public_text(raw, rules=hard_secret_rules)
            if p_hits:
                findings.append({"file": rel, "hits": len(p_hits), "rules": sorted({h.rule_id for h in p_hits})})

    mutable_prof_files: list[pathlib.Path] = []
    if smart_prof_dir.is_dir():
        mutable_prof_files.extend(sorted(smart_prof_dir.glob("*.json")))
        mutable_prof_files.extend(sorted(smart_prof_dir.glob("*.md")))
    if idx_prof_file.is_file():
        mutable_prof_files.append(idx_prof_file)

    for fp in mutable_prof_files:
        scanned_extra += 1
        raw = fp.read_text(encoding="utf-8")
        rel = fp.relative_to(root_path).as_posix()
        if fp.suffix.lower() == ".json":
            try:
                parsed_p = json.loads(raw)
            except Exception:
                cleaned_p, p_hits = sanitize_public_text(raw, rules=prof_public_rules)
                if p_hits:
                    findings.append({"file": rel, "hits": len(p_hits), "rules": sorted({h.rule_id for h in p_hits})})
                    if apply and cleaned_p != raw:
                        fp.write_text(cleaned_p, encoding="utf-8")
                        modified_files.append(rel)
                continue
            j_hits_p: list[SanitizeHit] = []
            cleaned_obj_p = _sanitize_json_tree(parsed_p, rules=prof_public_rules, hits_acc=j_hits_p)
            if j_hits_p:
                findings.append({"file": rel, "hits": len(j_hits_p), "rules": sorted({h.rule_id for h in j_hits_p})})
                if apply:
                    fp.write_text(json.dumps(cleaned_obj_p, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                    modified_files.append(rel)
        else:
            cleaned_p, p_hits = sanitize_public_text(raw, rules=prof_public_rules)
            if p_hits:
                findings.append({"file": rel, "hits": len(p_hits), "rules": sorted({h.rule_id for h in p_hits})})
                if apply and cleaned_p != raw:
                    fp.write_text(cleaned_p, encoding="utf-8")
                    modified_files.append(rel)

    shards_dir = root_path / "archive" / "shards"
    if shards_dir.is_dir():
        for gz in sorted(shards_dir.glob("*.jsonl.gz")):
            scanned_extra += 1
            rel = gz.relative_to(root_path).as_posix()
            try:
                raw_s = gzip.decompress(gz.read_bytes()).decode("utf-8", errors="ignore")
            except Exception as exc:
                findings.append({"file": rel, "hits": 1, "rules": [f"shard_corrupt:{type(exc).__name__}"]})
                continue
            _, s_hits = sanitize_public_text(raw_s, rules=hard_secret_rules)
            if s_hits:
                findings.append({"file": rel, "hits": len(s_hits), "rules": sorted({h.rule_id for h in s_hits})})
        zst_files = sorted(shards_dir.glob("*.jsonl.zst"))
        if zst_files:
            try:
                import zstandard as zstd  # type: ignore[import-not-found]
            except ImportError:
                for zf in zst_files:
                    scanned_extra += 1
                    findings.append({"file": zf.relative_to(root_path).as_posix(), "hits": 1, "rules": ["zstandard_missing_unscanned"]})
            else:
                dctx = zstd.ZstdDecompressor()
                for zf in zst_files:
                    scanned_extra += 1
                    rel = zf.relative_to(root_path).as_posix()
                    try:
                        raw_z = dctx.decompress(zf.read_bytes()).decode("utf-8", errors="ignore")
                    except Exception as exc:
                        findings.append({"file": rel, "hits": 1, "rules": [f"shard_corrupt:{type(exc).__name__}"]})
                        continue
                    _, z_hits = sanitize_public_text(raw_z, rules=hard_secret_rules)
                    if z_hits:
                        findings.append({"file": rel, "hits": len(z_hits), "rules": sorted({h.rule_id for h in z_hits})})

    return {
        "checked_files": len(targets) + scanned_extra,
        "files_with_findings": len(findings),
        "modified_files": modified_files,
        "findings": findings[:50],
        "rules": sorted(rules),
    }
