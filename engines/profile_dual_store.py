# -*- coding: utf-8 -*-
"""Dual Customer/Chat Profile Store (File 1 Immutable Raw + File 2 Mutable Smart Profile) & Cross-Identity Anti-Fraud Graph."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import pathlib
import re
import secrets
import sqlite3
import threading
from typing import Any

from engines.store import atomic_write_json, atomic_write_text, load_settings, now_iso, read_json, resolve_cfg_path
from guards.persona_guard import persona_config
from guards.public_repo_sanitizer import _NID_PATTERN, active_public_rules, sanitize_public_text, scrub_local_paths, scrub_national_ids_and_secrets

_PROFILE_IO_LOCK = threading.RLock()
_LOGGER = logging.getLogger(__name__)

_SAFE_IDENTITY_RULES = frozenset({"citation_tag", "national_id", "token"})
_PRIVATE_PREF_RULES = frozenset(
    {"citation_tag", "national_id", "token", "egy_mobile", "phone_mention", "email", "credential", "facebook_link"}
)

_DIGIT_TRANS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_INVIS_RE = re.compile(r"[\u0640\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]")
_NID_RE = _NID_PATTERN
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?2?01[0125]\d{8}|\d{10,13})(?!\d)")


def _normalize_digits(text: str) -> str:
    return _INVIS_RE.sub("", text or "").translate(_DIGIT_TRANS)
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_BOYCOTT_RE = re.compile(r"(?:مقاطع[ةه]|قاطع|بتوع\s*المقاطع|ضد\s*التجار|تشويه|افترا|حزب)", re.I)
_MANIPULATION_RE = re.compile(r"(?:صاحبي|صحبي|اخويا|رقمي\s+التاني|رقم\s+تاني|محفظتي\s+التانية|معايا\s+حساب|مسح|اتصفر)", re.I)
_PLATFORM_HINTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("PS5", ("ps5", "بلايستيشن 5", "playstation 5", "فايف")),
    ("PS4", ("ps4", "بلايستيشن 4", "playstation 4")),
    ("PlayStation", ("ps", "playstation", "بلايستيشن", "سوني")),
    ("Xbox", ("xbox", "اكس بوكس", "اكسبوكس")),
    ("PC", ("pc", "بي سي", "origin", "steam", "ويب اب", "web app")),
)
def _normalize_platforms_list(values: Any) -> list[str]:
    from engines.chat_organizer import normalize_platforms

    out: list[str] = []
    for item in values if isinstance(values, list) else [values]:
        raw = str(item or "").strip()
        if not raw:
            continue
        normalized = normalize_platforms([raw]) or [raw]
        for platform in normalized:
            p_s = str(platform or "").strip()
            if p_s and p_s not in out:
                out.append(p_s)
    return out
_ACCOUNT_RE = re.compile(r"(?i)\b(?:psn|ea\s*id|gamertag|steam(?:\s*id)?)\s*[:=\-]\s*([^\s,;|]{2,64})")
_FRIEND_RE = re.compile(r"(?:حساب\s+)?(?:صاحبي|صحبي|أخويا|اخويا|قريبي)\s*(?:اسمه|حسابه|بتاعه|:|-)?\s*([^\n،,;]{0,60})", re.I)
_SUPPLIER_RE = re.compile(
    r"(?<!\S)[وف]?(?:ال)?(?:مورد|تاجر|جروب\s*المقاطعة|جروب|جملة)(?![\u0621-\u064A])"
    r"\s*(?:اسمه|اسمها|بتاع|بتاعت|:|-)?\s*"
    r"((?:[^\s\n،,;:.!؟*`|\\/()\[\]]+(?:[ \t]+|$)){1,4})",
    re.I,
)

_KNOWN_CARD_MAX = 280
_STORE_NAME_FALLBACK = ("شهد", "السنيورة", "سنيورة", "سنيوره", "السنيوره")
_LINK_REQUEST_CUES = (
    "عاوز", "عايز", "تفاعل", "بنشتري", "بنبيع", "محتاج", "ابعت", "ياريت",
    "بيعلنوا", "بيعلن", "يعلنوا", "خدمات", "توفير", "شراء الكوينز", "بيع الكوينز",
    "الصفحه الجديده", "حاله السوق", "منشورات", "اسعارنا",
)
_LINK_SYMBOL_RE = re.compile(r"[*`~^|<>\\]|\.{2,}|//")
_LINK_TRIM_CHARS = " :-،,.()[]{}\"'«»"


def _norm_link_token(text: str) -> str:
    cleaned = re.sub(r"[\u064b-\u065f\u0670\u0640]", "", str(text or ""))
    cleaned = cleaned.translate(str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ة": "ه", "ى": "ي"}))
    return " ".join(cleaned.strip().lower().split())


def _clean_linked_entities(values: Any, *, root: str | pathlib.Path | None = None) -> list[str]:
    """Reject regex fragments, symbol-wrapped noise, store persona names, and generic request phrases."""
    settings: dict[str, Any] = {}
    if root is not None:
        try:
            settings = load_settings(pathlib.Path(root).resolve())
        except Exception as exc:
            _LOGGER.warning("persona settings unavailable for linked-entity cleaning (%s)", exc)
            settings = {}
    cfg = persona_config(settings)
    banned = {_norm_link_token(name) for name in _STORE_NAME_FALLBACK}
    for key in ("owner_name", "store_name", "handle"):
        for token in re.split(r"[\s_#]+", str(cfg.get(key) or "")):
            norm_token = _norm_link_token(token)
            if len(norm_token) >= 3:
                banned.add(norm_token)

    out: list[str] = []
    for item in values if isinstance(values, list) else [values]:
        raw = re.sub(r"\s+", " ", str(item or "")).strip()
        if not raw or _LINK_SYMBOL_RE.search(raw):
            continue
        raw = raw.strip(_LINK_TRIM_CHARS)
        raw = re.sub(r"^(?:يا\s+)", "", raw).strip()
        if not raw:
            continue
        norm = _norm_link_token(raw)
        tokens = [t for t in norm.split(" ") if t]
        if not tokens or len(tokens) > 4:
            continue
        if any(t in banned for t in tokens):
            continue
        if any(cue in norm for cue in _LINK_REQUEST_CUES):
            continue
        if len(re.findall(r"[A-Za-z\u0621-\u064A]", raw)) < 3:
            continue
        if raw not in out:
            out.append(raw)
    return out


def _build_known_card(parts: list[str], *, summary_ar: str = "") -> str:
    """Render the compact facts card (<= 280 chars) and never let it duplicate the narrative summary."""
    card = _strip_private_pref_pii(" | ".join(p for p in parts if str(p).strip()))
    card = _strip_public_profile_leaks(card)[:_KNOWN_CARD_MAX]
    if summary_ar and _norm_link_token(card) == _norm_link_token(summary_ar):
        return ""
    return card


def _infer_preferred_tone(texts: list[str]) -> str:
    clean = [str(t).strip() for t in texts if str(t).strip()]
    if not clean:
        return "unknown"
    joined = " ".join(clean)
    lower = joined.lower()
    if any(cue in joined for cue in ("حضرتك", "لو سمحت", "من فضلك", "فندم")):
        return "formal_polite"
    if any(cue in joined for cue in ("يا باشا", "يا صاحبي", "بص", "إيه الدنيا")):
        return "casual_egyptian"
    if re.search(r"[😀-🙏🌀-🫶❤♥😂🤣😊😍😘😉😄😅]", joined) or any(cue in joined for cue in ("حبيبي", "يا غالي", "تسلم يا كبير")):
        return "warm_playful"
    letters = re.findall(r"[A-Za-z\u0600-\u06ff]", joined)
    if letters and sum(ch.isascii() for ch in letters) > len(letters) / 2:
        return "english"
    if all(len(t) < 30 for t in clean) or all(re.fullmatch(r"[\d\W_]+", t) for t in clean):
        return "concise_direct"
    if re.search(r"[\u0600-\u06ff]", lower):
        return "casual_egyptian"
    return "unknown"
_PAYMENT_HINTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Vodafone Cash", ("فودافون", "vf", "vodafone")),
    ("InstaPay", ("انستا", "انستاباي", "instapay")),
    ("Telda", ("تيلدا", "telda")),
    ("Binance USDT", ("usdt", "binance", "باينانس", "كريبتو")),
    ("Etisalat Cash", ("اتصالات",)),
    ("Orange Cash", ("اورنج",)),
    ("WE Pay", ("we pay", "وي باي")),
    ("تحويل بنكي", ("بنك", "حساب بنكي", "بنكي")),
)
_GOV_LIST = (
    "القاهرة", "الجيزة", "الاسكندرية", "الإسكندرية", "الدقهلية", "المنصورة", "الشرقية",
    "الغربية", "طنطا", "المنوفية", "القليوبية", "البحيرة", "الفيوم", "بني سويف",
    "المنيا", "اسيوط", "أسيوط", "سوهاج", "قنا", "الاقصر", "الأقصر", "اسوان", "أسوان",
    "بورسعيد", "السويس", "الاسماعيلية", "الإسماعيلية", "دمياط", "كفر الشيخ",
)


def _strip_hard_secrets(text: str) -> str:
    """Keep historical business phones/emails intact while scrubbing live API tokens, credentials, tags, and NIDs."""
    return scrub_national_ids_and_secrets(text or "")


def _strip_private_pref_pii(text: str) -> str:
    """Scrub phones, emails, social links, credentials, tokens, and NIDs from semantic preference/like lists."""
    cleaned, _ = sanitize_public_text(text or "", rules=_PRIVATE_PREF_RULES)
    return cleaned


def _strip_public_profile_leaks(text: str) -> str:
    """Remove local machine paths from public/profile-facing fields."""
    return re.sub(r"[ \t]{2,}", " ", scrub_local_paths(text)).strip()


def _ensure_privacy_salt(root: pathlib.Path) -> str:
    lp = root / "config" / "local_paths.json"
    existing = read_json(lp, default={}) if lp.is_file() else {}
    if not isinstance(existing, dict):
        existing = {}
    salt = str(existing.get("privacy_salt") or "").strip()
    if not salt:
        salt = secrets.token_hex(16)
        existing["privacy_salt"] = salt
        lp.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_json(lp, existing)
    return salt


def _hash_national_id(nid: str, root: str | pathlib.Path | None = None) -> str:
    """Return a salted HMAC-SHA256 fingerprint (pass root consistently so _ensure_privacy_salt matches across callers)."""
    clean_nid = re.sub(r"\D+", "", _normalize_digits(nid))
    salt = ""
    if root is not None:
        try:
            salt = _ensure_privacy_salt(pathlib.Path(root).resolve())
        except Exception as exc:
            _LOGGER.warning("privacy_salt unavailable for %s (%s); falling back to unsalted NID digest", root, exc)
            salt = ""
    msg = f"wb-nid:{clean_nid}".encode("utf-8")
    if salt:
        digest = hmac.new(salt.encode("utf-8"), msg, hashlib.sha256).hexdigest()[:16]
    else:
        digest = hashlib.sha256(f"wb-nid::{clean_nid}".encode("utf-8")).hexdigest()[:16]
    return f"nid_{digest}"


def _sanitize_meta_value(val: Any) -> Any:
    if isinstance(val, str):
        return _strip_hard_secrets(val)
    if isinstance(val, list):
        return [_sanitize_meta_value(v) for v in val]
    if isinstance(val, dict):
        return {k: _sanitize_meta_value(v) for k, v in val.items()}
    return val


def _is_live_profile_key(profile_key: str) -> bool:
    return str(profile_key or "").startswith("tg_")


def _profile_dir(root_path: pathlib.Path, settings: dict[str, Any], *, profile_key: str = "") -> pathlib.Path:
    if _is_live_profile_key(profile_key):
        if "live_profiles_dir" in settings.get("paths", {}):
            return resolve_cfg_path(root_path, settings, "live_profiles_dir")
        return root_path / "state" / "live_profiles"
    if "dual_profiles_dir" in settings.get("paths", {}):
        return resolve_cfg_path(root_path, settings, "dual_profiles_dir")
    return root_path / "archive" / "profiles"


def _open_identity_db(root_path: pathlib.Path) -> sqlite3.Connection:
    dbp = root_path / "state" / "identity_index.db"
    dbp.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(dbp), timeout=15.0)
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA busy_timeout=15000;")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS profile_identities (
            kind TEXT NOT NULL,
            norm_value TEXT NOT NULL,
            profile_key TEXT NOT NULL,
            PRIMARY KEY (kind, norm_value, profile_key)
        )
        """
    )
    con.execute("CREATE INDEX IF NOT EXISTS idx_pi_lookup ON profile_identities(kind, norm_value);")
    con.execute("CREATE INDEX IF NOT EXISTS idx_pi_pk ON profile_identities(profile_key);")
    return con


def _upsert_profile_in_identity_db(root_path: pathlib.Path, prof: dict[str, Any]) -> None:
    pk = str(prof.get("profile_key") or "").strip()
    if not pk:
        return
    rows: list[tuple[str, str, str]] = []
    for ph in prof.get("phones") or []:
        np = _normalize_phone(str(ph))
        if np:
            rows.append(("phone", np, pk))
    for em in prof.get("emails") or []:
        em_s = str(em).strip().lower()
        if em_s:
            rows.append(("email", em_s, pk))
    for nh in prof.get("national_id_hashes") or []:
        nh_s = str(nh).strip()
        if nh_s:
            rows.append(("nid", nh_s, pk))
    for nk in prof.get("whatsapp_nicknames") or []:
        nk_s = str(nk).strip().lower()
        if nk_s:
            rows.append(("nick", nk_s, pk))
    if "boycott_signal" in (prof.get("risk_flags") or []):
        rows.append(("boycott", pk, pk))
    con = _open_identity_db(root_path)
    try:
        con.execute("BEGIN IMMEDIATE;")
        con.execute("DELETE FROM profile_identities WHERE profile_key = ?", (pk,))
        if rows:
            con.executemany(
                "INSERT OR IGNORE INTO profile_identities(kind, norm_value, profile_key) VALUES (?, ?, ?)",
                rows,
            )
        con.commit()
    finally:
        con.close()


def _normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D+", "", raw or "")
    if digits.startswith("20") and len(digits) == 12:
        digits = "0" + digits[2:]
    elif digits.startswith("1") and len(digits) == 10:
        digits = "0" + digits
    return digits


def _safe_key(canonical_jid: str, chat_row_id: int) -> str:
    base = re.sub(r"[^A-Za-z0-9._-]+", "_", (canonical_jid or f"chat_{chat_row_id}").split("@")[0]).strip("_")
    return f"chat_{int(chat_row_id)}_{base}" if base else f"chat_{int(chat_row_id)}"


def _sha256_json(obj: Any) -> str:
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def ensure_immutable_raw_profile(
    root: str | pathlib.Path,
    *,
    profile_key: str,
    chat_row_id: int,
    canonical_jid: str,
    raw_messages: list[dict[str, Any]],
    source_meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Create File 1 (Immutable Raw Profile) once and NEVER allow mutating/deleting baseline raw records.
    If called again with newer messages only, records them strictly into `append_only_events`.
    """
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    raw_dir = _profile_dir(root_path, settings, profile_key=profile_key) / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_path = raw_dir / f"{profile_key}.json"

    safe_msgs = [
        {
            "msg_id": int(m.get("msg_id", 0)),
            "from_me": bool(m.get("from_me", False)),
            "timestamp": int(m.get("timestamp", 0)),
            "text_data": _strip_hard_secrets(str(m.get("text_data") or "")),
        }
        for m in raw_messages
    ]

    if not raw_path.is_file():
        baseline = {
            "chat_row_id": int(chat_row_id),
            "canonical_jid": str(canonical_jid),
            "created_at": now_iso(),
            "source_meta": _sanitize_meta_value(dict(source_meta or {})),
            "messages": safe_msgs,
        }
        doc = {
            "schema_version": "1.0",
            "file_role": "immutable_raw_file_1",
            "immutable": True,
            "allow_delete": False,
            "profile_key": profile_key,
            "baseline_sha256": _sha256_json(baseline),
            "immutable_raw": baseline,
            "append_only_events": [],
        }
        atomic_write_json(raw_path, doc)
        return {"action": "created", "path": raw_path.as_posix(), "baseline_sha256": doc["baseline_sha256"]}

    existing = read_json(raw_path, default={})
    expected_sha = str(existing.get("baseline_sha256") or "")
    actual_sha = _sha256_json(existing.get("immutable_raw") or {})
    tampered = bool(expected_sha) and actual_sha != expected_sha
    if tampered:
        return {
            "action": "blocked_tampered_baseline",
            "allowed": False,
            "path": raw_path.as_posix(),
            "baseline_sha256": expected_sha,
            "baseline_tampered": True,
        }
    base_ids = {(int(m.get("msg_id", 0)), int(m.get("timestamp", 0))) for m in (existing.get("immutable_raw") or {}).get("messages", [])}
    seen_app = {(int(m.get("msg_id", 0)), int(m.get("timestamp", 0))) for m in existing.get("append_only_events", [])}
    new_items = [m for m in safe_msgs if (m["msg_id"], m["timestamp"]) not in base_ids and (m["msg_id"], m["timestamp"]) not in seen_app]
    if not new_items:
        return {
            "action": "immutable_locked_no_change",
            "path": raw_path.as_posix(),
            "baseline_sha256": expected_sha,
            "baseline_tampered": tampered,
        }

    appended = list(existing.get("append_only_events") or [])
    for item in new_items:
        appended.append({**item, "recorded_at": now_iso(), "event_sha256": _sha256_json(item)})
    # Never alter `immutable_raw` or `baseline_sha256`
    existing["append_only_events"] = appended
    atomic_write_json(raw_path, existing)
    return {
        "action": "appended_only",
        "appended_count": len(new_items),
        "path": raw_path.as_posix(),
        "baseline_sha256": expected_sha,
        "baseline_tampered": tampered,
    }


def attempt_mutate_raw_profile(root: str | pathlib.Path, *, profile_key: str) -> dict[str, Any]:
    """Explicit guard API: refuses in-place edits or deletions of File 1 (Immutable Raw)."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    raw_path = _profile_dir(root_path, settings, profile_key=profile_key) / "raw" / f"{profile_key}.json"
    return {
        "allowed": False,
        "reason": "IMMUTABLE_RAW_FILE_1_LOCKED",
        "path": raw_path.as_posix(),
        "exists": raw_path.is_file(),
    }


def _extract_profile_features(
    *,
    canonical_jid: str,
    raw_texts: list[str],
    nicknames: list[str],
    ai_organized: dict[str, Any] | None = None,
    root: str | pathlib.Path | None = None,
) -> dict[str, Any]:
    joined_raw = "\n".join(raw_texts + nicknames)
    nid_matches = _NID_PATTERN.findall(joined_raw)
    if not nid_matches:
        nid_matches = _NID_PATTERN.findall(_normalize_digits(joined_raw))
    nid_hashes = sorted({_hash_national_id(nid, root) for nid in nid_matches})
    # Scrub 14-digit National IDs & live tokens BEFORE phone/email regex matching so NID digits never leak as phones
    joined = _strip_hard_secrets(joined_raw)
    lower_j = joined.lower()

    platforms: list[str] = []
    for p_name, kws in _PLATFORM_HINTS:
        if any(kw in lower_j for kw in kws):
            for p_norm in _normalize_platforms_list([p_name]):
                if p_norm not in platforms:
                    platforms.append(p_norm)

    payments: list[str] = []
    for pm_name, kws in _PAYMENT_HINTS:
        if any(kw in lower_j for kw in kws) and pm_name not in payments:
            payments.append(pm_name)

    gov = ""
    for g in _GOV_LIST:
        if g in joined:
            gov = g
            break

    phones: list[str] = []
    jid_num = canonical_jid.split("@")[0] if "@s.whatsapp.net" in canonical_jid else ""
    if jid_num:
        np = _normalize_phone(jid_num)
        if np:
            phones.append(np)
    for m in _PHONE_RE.findall(joined):
        np = _normalize_phone(m)
        if np and np not in phones:
            phones.append(np)

    emails = sorted({e.lower() for e in _EMAIL_RE.findall(joined)})
    risk_flags: list[str] = []
    if _BOYCOTT_RE.search(joined):
        risk_flags.append("boycott_signal")
    if _MANIPULATION_RE.search(joined):
        risk_flags.append("multi_account_or_referral_claim")

    org_inner = (ai_organized or {}).get("organized") if isinstance(ai_organized, dict) and "organized" in ai_organized else (ai_organized or {})
    if not isinstance(org_inner, dict):
        org_inner = {}
    for p_norm in _normalize_platforms_list(org_inner.get("platforms") or []):
        if p_norm and p_norm not in platforms:
            platforms.append(p_norm)
    for pm in org_inner.get("payment_methods") or []:
        if str(pm) and str(pm) not in payments:
            payments.append(str(pm))

    role_guess = str(org_inner.get("role_guess") or "general")
    if "boycott_signal" in risk_flags and role_guess == "general":
        role_guess = "boycott_suspect"

    def _rich_list(found: list[str], extra: Any, *, limit: int = 12) -> list[str]:
        out_r: list[str] = []
        for x in [*found, *(extra if isinstance(extra, list) else [])]:
            sx = _strip_private_pref_pii(str(x or "").strip()).strip(" :-،,")
            sx = re.sub(r"\s+", " ", sx)
            if sx and len(sx) >= 2 and sx not in out_r:
                out_r.append(sx)
        return out_r[:limit]

    customer_texts = [str(t) for t in raw_texts if str(t).strip()]
    game_accounts = _rich_list([m.strip() for m in _ACCOUNT_RE.findall(joined)], org_inner.get("game_accounts"))
    if not game_accounts and re.search(r"(?:حساب\s+تاني|حسابين|معايا\s+حساب|اكونت\s+تاني)", joined):
        game_accounts = ["multi_account_claim"]
    friends_found = [f"صاحبي {m.strip()}".strip() if m.strip() else "صاحبي" for m in _FRIEND_RE.findall(joined)]
    linked_friends = _rich_list(friends_found, org_inner.get("linked_friends"))
    suppliers_found = [m.strip() for m in _SUPPLIER_RE.findall(joined) if m.strip()]
    role_hint = str(org_inner.get("role_guess") or "")
    supplier_inputs = [*(org_inner.get("supplier_cues") or []), *(org_inner.get("linked_suppliers") or [])]
    if role_hint != "merchant_wa":
        supplier_inputs = [*suppliers_found, *supplier_inputs]
    linked_suppliers = _clean_linked_entities(
        _rich_list([], supplier_inputs),
        root=root,
    )
    preferred_tone = str(org_inner.get("preferred_tone") or "") or _infer_preferred_tone(customer_texts)
    summary_ar = _strip_hard_secrets(str(org_inner.get("summary_ar") or ""))
    known_parts: list[str] = [
        f"التصنيف: {role_guess or 'general'}",
        f"المنصات: {' / '.join(platforms) if platforms else 'غير محدد'}",
        f"الدفع: {' / '.join(payments) if payments else 'غير محدد'}",
        f"النبرة: {preferred_tone or 'unknown'}",
    ]
    if gov:
        known_parts.append(f"المحافظة: {gov}")
    if game_accounts:
        known_parts.append(f"حسابات: {', '.join(game_accounts[:2])}")
    if linked_suppliers:
        known_parts.append(f"موردون: {', '.join(linked_suppliers[:2])}")
    if linked_friends:
        known_parts.append(f"أصحاب: {', '.join(linked_friends[:2])}")
    known_summary_ar = _build_known_card(known_parts, summary_ar=summary_ar)

    return {
        "platforms": platforms,
        "payment_methods": payments,
        "governorate": gov,
        "phones": phones[:20],
        "emails": emails[:20],
        "national_id_hashes": nid_hashes[:10],
        "risk_flags": risk_flags,
        "role_classification": role_guess,
        "summary_ar": summary_ar,
        "game_accounts": game_accounts,
        "linked_friends": linked_friends,
        "linked_suppliers": linked_suppliers,
        "preferred_tone": preferred_tone,
        "known_summary_ar": known_summary_ar,
    }


def upsert_smart_profile(
    root: str | pathlib.Path,
    *,
    profile_key: str,
    updates: dict[str, Any],
    overwrite_editable: bool = False,
) -> dict[str, Any]:
    """Create or update File 2 (Mutable Smart Profile .json + .md) without ever touching File 1 Raw."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    smart_dir = _profile_dir(root_path, settings, profile_key=profile_key) / "smart"
    smart_dir.mkdir(parents=True, exist_ok=True)
    j_path = smart_dir / f"{profile_key}.json"
    m_path = smart_dir / f"{profile_key}.md"

    existing = read_json(j_path, default={}) if j_path.is_file() else {}
    notes = existing.get("editable_notes") or []
    if updates.get("add_note"):
        notes = [*notes, {"timestamp": now_iso(), "note": _strip_hard_secrets(str(updates["add_note"]))}][-30:]

    def _clean_list(items: Any, *, strict_pii: bool = False) -> list[str]:
        out_l: list[str] = []
        scrubber = _strip_private_pref_pii if strict_pii else _strip_hard_secrets
        for x in items or []:
            sx = scrubber(str(x or "").strip())
            if sx and sx not in out_l:
                out_l.append(sx)
        return sorted(out_l)

    summary_in = _strip_hard_secrets(str(updates.get("summary_ar") or existing.get("summary_ar") or ""))
    known_in = _strip_private_pref_pii(str(updates.get("known_summary_ar") or existing.get("known_summary_ar") or ""))[:_KNOWN_CARD_MAX]
    if summary_in and _norm_link_token(known_in) == _norm_link_token(summary_in):
        known_in = ""

    merged: dict[str, Any] = {
        "schema_version": "1.1",
        "file_role": "mutable_smart_profile_file_2",
        "immutable": False,
        "profile_key": profile_key,
        "linked_raw_file": f"../raw/{profile_key}.json",
        "created_at": existing.get("created_at") or now_iso(),
        "updated_at": now_iso(),
        "chat_row_id": int(updates.get("chat_row_id", existing.get("chat_row_id", 0))),
        "canonical_jid": _strip_hard_secrets(str(updates.get("canonical_jid", existing.get("canonical_jid", "")))),
        "whatsapp_nicknames": _clean_list([*(existing.get("whatsapp_nicknames") or []), *(updates.get("whatsapp_nicknames") or [])], strict_pii=True),
        "role_classification": str(
            updates.get("role_classification")
            if (overwrite_editable or not existing.get("role_classification") or existing.get("role_classification") == "general")
            else existing.get("role_classification")
        ),
        "platforms": sorted({*(existing.get("platforms") or []), *(updates.get("platforms") or [])}),
        "game_accounts": _clean_list([*(existing.get("game_accounts") or []), *(updates.get("game_accounts") or [])], strict_pii=True),
        "linked_friends": _clean_list([*(existing.get("linked_friends") or []), *(updates.get("linked_friends") or [])], strict_pii=True),
        "linked_suppliers": _clean_list([*(existing.get("linked_suppliers") or []), *(updates.get("linked_suppliers") or [])], strict_pii=True),
        "preferred_tone": _strip_private_pref_pii(str(updates.get("preferred_tone") or existing.get("preferred_tone") or "unknown")),
        "known_summary_ar": known_in,
        "payment_methods": sorted({*(existing.get("payment_methods") or []), *(updates.get("payment_methods") or [])}),
        "governorate": _strip_hard_secrets(str(updates.get("governorate") or existing.get("governorate") or "")),
        "phones": sorted({*(existing.get("phones") or []), *(updates.get("phones") or [])}),
        "emails": sorted({*(existing.get("emails") or []), *(updates.get("emails") or [])}),
        "national_id_hashes": sorted({*(existing.get("national_id_hashes") or []), *(updates.get("national_id_hashes") or [])}),
        "preferences": _clean_list([*(existing.get("preferences") or []), *(updates.get("preferences") or [])], strict_pii=True),
        "likes": _clean_list([*(existing.get("likes") or []), *(updates.get("likes") or [])], strict_pii=True),
        "dislikes": _clean_list([*(existing.get("dislikes") or []), *(updates.get("dislikes") or [])], strict_pii=True),
        "interactions_count": int(updates.get("interactions_count", existing.get("interactions_count", 0))),
        "vip_tier": str(updates.get("vip_tier") or existing.get("vip_tier") or "standard"),
        "risk_flags": sorted({*(existing.get("risk_flags") or []), *(updates.get("risk_flags") or [])}),
        "summary_ar": summary_in,
        "editable_notes": notes,
    }
    atomic_write_json(j_path, merged)

    raw_rel_dir = "state/live_profiles/raw" if _is_live_profile_key(profile_key) else "archive/profiles/raw"
    md_lines = [
        f"# بروفايل ذكي (ملف 2 قابل للتعديل): `{profile_key}`",
        "",
        f"- **schema_version:** `{merged['schema_version']}`",
        f"- **ملف الخام المحمي (ملف 1):** `{raw_rel_dir}/{profile_key}.json`",
        f"- **التصنيف:** `{merged['role_classification']}` | **VIP:** `{merged['vip_tier']}`",
        f"- **الألقاب على واتساب:** `{', '.join(merged['whatsapp_nicknames']) or '-'}`",
        f"- **المنصات:** `{', '.join(merged['platforms']) or '-'}` | **المحافظة:** `{merged['governorate'] or '-'}`",
        f"- **وسائل الدفع:** `{', '.join(merged['payment_methods']) or '-'}`",
        f"- **حسابات اللعبة:** `{', '.join(merged['game_accounts']) or '-'}`",
        f"- **أصحاب مرتبطون:** `{', '.join(merged['linked_friends']) or '-'}`",
        f"- **موردون / جروبات:** `{', '.join(merged['linked_suppliers']) or '-'}`",
        f"- **النبرة المفضلة:** `{merged['preferred_tone'] or '-'}`",
        f"- **التفضيلات:** `{', '.join(merged['preferences']) or '-'}`",
        f"- **يحب:** `{', '.join(merged['likes']) or '-'}` | **يكره / يتضايق من:** `{', '.join(merged['dislikes']) or '-'}`",
        f"- **الأرقام المرصودة:** `{', '.join(merged['phones']) or '-'}`",
        f"- **إيميلات مذكورة:** `{', '.join(merged['emails']) or '-'}`",
        f"- **بصمات هوية مشفرة:** `{len(merged['national_id_hashes'])}`",
        f"- **مؤشرات التلاعب / المقاطعة:** `{', '.join(merged['risk_flags']) or 'سليم'}`",
        f"- **ملخص السياق:** {merged['summary_ar'] or '-'}",
        f"- **بطاقة عارف عنك:** {merged['known_summary_ar'] or '-'}",
        "",
    ]
    atomic_write_text(m_path, "\n".join(md_lines))
    return merged


def get_smart_profile(root: str | pathlib.Path, profile_key: str) -> dict[str, Any]:
    """Read File 2 (Mutable Smart Profile) for a profile key, returning {} if absent."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    p = _profile_dir(root_path, settings, profile_key=profile_key) / "smart" / f"{profile_key}.json"
    if not p.is_file() and _is_live_profile_key(profile_key):
        # Backward fallback for any legacy sandbox fixture placed under dual_profiles_dir
        p = _profile_dir(root_path, settings, profile_key="") / "smart" / f"{profile_key}.json"
    if not p.is_file():
        return {}
    data = read_json(p, default={})
    return data if isinstance(data, dict) else {}


def record_customer_chat_profile(
    root: str | pathlib.Path,
    *,
    user_id: str | int,
    user_text: str,
    slots: dict[str, Any] | None = None,
    intent: str = "",
    likes: list[str] | None = None,
    dislikes: list[str] | None = None,
) -> dict[str, Any]:
    """
    Persist every live/simulated customer turn into File 1 (append-only Immutable Raw) and
    File 2 (Mutable Smart Profile) so the assistant remembers platform, payment method, and preferences.
    """
    import time

    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    uid_raw = str(user_id).strip()
    pk = f"tg_{int(uid_raw)}" if uid_raw.lstrip("-").isdigit() else f"tg_{re.sub(r'[^A-Za-z0-9._-]+', '_', uid_raw)}"
    canonical_jid = f"{pk}@telegram"
    is_live_tg = _is_live_profile_key(pk)

    with _PROFILE_IO_LOCK:
        raw_path = _profile_dir(root_path, settings, profile_key=pk) / "raw" / f"{pk}.json"
        raw_doc = read_json(raw_path, default={}) if raw_path.is_file() else {}
        existing_raw_cnt = len((raw_doc.get("immutable_raw") or {}).get("messages", [])) + len(
            raw_doc.get("append_only_events", [])
        )
        msg_ts = int(time.time())
        msg_text_clean = _strip_private_pref_pii(user_text) if is_live_tg else user_text
        ensure_immutable_raw_profile(
            root_path,
            profile_key=pk,
            chat_row_id=0,
            canonical_jid=canonical_jid,
            raw_messages=[
                {
                    "msg_id": existing_raw_cnt + 1,
                    "from_me": False,
                    "timestamp": msg_ts,
                    "text_data": msg_text_clean,
                }
            ],
            source_meta={"channel": "telegram_simulator", "user_id": uid_raw},
        )

        existing_smart = get_smart_profile(root_path, pk)
        feats = _extract_profile_features(
            canonical_jid=canonical_jid,
            raw_texts=[user_text],
            nicknames=[],
            ai_organized=None,
            root=root_path,
        )
        platforms = list(feats.get("platforms") or [])
        payments = list(feats.get("payment_methods") or [])
        prefs: list[str] = []
        if isinstance(slots, dict):
            if slots.get("platform") and str(slots["platform"]) not in platforms:
                platforms.append(str(slots["platform"]))
            if slots.get("payment_method") and str(slots["payment_method"]) not in payments:
                payments.append(str(slots["payment_method"]))
            if slots.get("transfer_type"):
                prefs.append(f"transfer_type:{slots['transfer_type']}")
            if slots.get("account_tier"):
                prefs.append(f"account_tier:{slots['account_tier']}")
        if intent in {
            "buy_coins",
            "sell_coins",
            "accounts_sharing",
            "snipe_wholesale",
            "fut_boosting_challenges",
            "digital_cards_store",
        }:
            prefs.append(f"service:{intent}")

        new_cnt = int(existing_smart.get("interactions_count", 0)) + 1
        merged = upsert_smart_profile(
            root_path,
            profile_key=pk,
            updates={
                "chat_row_id": 0,
                "canonical_jid": canonical_jid,
                "platforms": platforms,
                "payment_methods": payments,
                "preferences": prefs,
                "likes": list(likes or []),
                "dislikes": list(dislikes or []),
                "governorate": feats.get("governorate") or "",
                "phones": feats.get("phones") or [],
                "emails": feats.get("emails") or [],
                "national_id_hashes": feats.get("national_id_hashes") or [],
                "interactions_count": new_cnt,
                "risk_flags": feats.get("risk_flags") or [],
                "role_classification": feats.get("role_classification") or "general",
                "summary_ar": feats.get("summary_ar") or "",
                "game_accounts": feats.get("game_accounts") or [],
                "linked_friends": feats.get("linked_friends") or [],
                "linked_suppliers": feats.get("linked_suppliers") or [],
                "preferred_tone": feats.get("preferred_tone") if feats.get("preferred_tone") not in (None, "", "unknown") else "",
                "known_summary_ar": feats.get("known_summary_ar") or "",
            },
        )
        # O(1) incremental SQLite identity index update instead of O(N) disk glob on every turn
        _upsert_profile_in_identity_db(root_path, merged)
        quote = _strip_private_pref_pii(user_text or "").strip()[:400]
        if quote:
            fact_items: list[tuple[str, Any]] = []
            if platforms:
                fact_items.append(("platforms", sorted(set(platforms))))
            if feats.get("game_accounts"):
                fact_items.append(("game_accounts", list(feats["game_accounts"])))
            if feats.get("preferred_tone") not in (None, "", "unknown"):
                fact_items.append(("preferred_tone", feats["preferred_tone"]))
            for f_key, f_val in fact_items:
                try:
                    from engines.bitemporal_memory import record_temporal_fact
                    record_temporal_fact(root_path, entity_id=pk, fact_domain="profile", fact_key=f_key, fact_value=f_val, source_quote=quote)
                except Exception as exc:
                    _LOGGER.warning("temporal fact %s for %s skipped (%s)", f_key, pk, exc)
        return merged


def sync_temporal_facts_from_memories(root: str | pathlib.Path, *, limit: int = 200) -> dict[str, Any]:
    """Feed temporal_facts from chat_memories read-only without writing profile files."""
    from engines.bitemporal_memory import record_temporal_fact

    root_path = pathlib.Path(root).resolve()
    pipe_db = root_path / "state" / "pipeline.db"
    stats: dict[str, Any] = {"rows_scanned": 0, "facts_recorded": 0, "errors": 0}
    if not pipe_db.is_file():
        stats["status"] = "no_pipeline_db"
        return stats
    try:
        con = sqlite3.connect(f"file:{pipe_db.as_posix()}?mode=ro", uri=True)
        try:
            rows = con.execute("SELECT seq_num, canonical_jid, summary_text, ai_organized_json FROM chat_memories ORDER BY seq_num LIMIT ?", (max(0, int(limit)),)).fetchall()
        finally:
            con.close()
    except sqlite3.Error as exc:
        _LOGGER.warning("chat_memories unreadable (%s)", exc)
        stats["status"] = "chat_memories_unavailable"
        return stats
    for seq_num, jid, summary_text, ai_json in rows:
        stats["rows_scanned"] += 1
        quote = _strip_private_pref_pii(str(summary_text or "")).strip()[:400]
        if not quote:
            continue
        try:
            ai_org = json.loads(ai_json) if ai_json else {}
        except (TypeError, ValueError):
            ai_org = {}
        feats = _extract_profile_features(canonical_jid=str(jid or ""), raw_texts=[str(summary_text or "")], nicknames=[], ai_organized=ai_org if isinstance(ai_org, dict) else {}, root=root_path)
        entity_id = _strip_hard_secrets(str(jid or f"seq_{seq_num}"))
        items: list[tuple[str, str, Any]] = [("platform", f"platform:{p}", p) for p in feats.get("platforms") or []]
        if feats.get("preferred_tone") not in (None, "", "unknown"):
            items.append(("preferred_tone", "preferred_tone", feats["preferred_tone"]))
        if feats.get("role_classification"):
            items.append(("role_guess", "role_guess", feats["role_classification"]))
        for _, f_key, f_val in items:
            try:
                record_temporal_fact(root_path, entity_id=entity_id, fact_domain="profile", fact_key=f_key, fact_value=f_val, source_quote=quote, source_chat_seq=int(seq_num or 0))
                stats["facts_recorded"] += 1
            except Exception as exc:
                stats["errors"] += 1
                _LOGGER.warning("sync temporal fact %s for %s failed (%s)", f_key, entity_id, exc)
    stats["status"] = "ok"
    return stats


def rebuild_identity_index(
    root: str | pathlib.Path, *, sync_all_from_memories: bool = True
) -> dict[str, Any]:
    """Build public profile lookups and the private SQLite identity index."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    pdir = _profile_dir(root_path, settings)
    smart_dir = pdir / "smart"
    by_phone: dict[str, list[str]] = {}
    by_email: dict[str, list[str]] = {}
    by_nid_hash: dict[str, list[str]] = {}
    by_nick: dict[str, list[str]] = {}
    boycott_keys: list[str] = []
    role_tags: dict[str, list[str]] = {}
    total = 0

    if smart_dir.is_dir():
        for fp in sorted(smart_dir.glob("*.json")):
            total += 1
            data = read_json(fp, default={})
            pk = str(data.get("profile_key") or fp.stem)
            for ph in data.get("phones") or []:
                np = _normalize_phone(str(ph))
                if np:
                    by_phone.setdefault(np, []).append(pk)
            for em in data.get("emails") or []:
                by_email.setdefault(str(em).lower(), []).append(pk)
            for nh in data.get("national_id_hashes") or []:
                nh_s = str(nh).strip()
                if nh_s:
                    by_nid_hash.setdefault(nh_s, []).append(pk)
            for nk in data.get("whatsapp_nicknames") or []:
                cleaned_nk, _ = sanitize_public_text(str(nk), rules={"citation_tag", "national_id", "token", "egy_mobile", "phone_mention", "email", "cash_price", "cash_price_prefix", "colloquial_cash_price"})
                n_low = cleaned_nk.strip().lower()
                if n_low:
                    by_nick.setdefault(n_low, []).append(pk)
            role = str(data.get("role_classification") or "").strip().lower()
            if role and role != "general":
                role_tags.setdefault(role, []).append(pk)
            if "boycott_signal" in (data.get("risk_flags") or []):
                boycott_keys.append(pk)

    index = {
        "updated_at": now_iso(),
        "profiles_total": total,
        "phones_count": len(by_phone),
        "emails_count": len(by_email),
        "national_id_hashes_count": len(by_nid_hash),
        "boycott_profiles": boycott_keys,
        "by_phone": by_phone,
        "by_email": by_email,
        "by_national_id_hash": by_nid_hash,
        "by_nickname": by_nick,
        "role_tags": role_tags,
    }
    all_rows: list[tuple[str, str, str]] = []
    for kind, mapping in (("phone", by_phone), ("email", by_email), ("nid", by_nid_hash), ("nick", by_nick), ("role", role_tags)):
        for value, profile_keys in mapping.items():
            all_rows.extend((kind, value, pk) for pk in profile_keys)
    all_rows.extend(("boycott", pk, pk) for pk in boycott_keys)

    live_smart_dir = _profile_dir(root_path, settings, profile_key="tg_0") / "smart"
    if live_smart_dir.is_dir():
        for fp in sorted(live_smart_dir.glob("*.json")):
            data = read_json(fp, default={})
            pk = str(data.get("profile_key") or fp.stem)
            for ph in data.get("phones") or []:
                normalized = _normalize_phone(str(ph))
                if normalized:
                    all_rows.append(("phone", normalized, pk))
            for field, kind in (("emails", "email"), ("national_id_hashes", "nid"), ("whatsapp_nicknames", "nick")):
                for value in data.get(field) or []:
                    cleaned = str(value).strip().lower()
                    if cleaned:
                        all_rows.append((kind, cleaned, pk))
            if "boycott_signal" in (data.get("risk_flags") or []):
                all_rows.append(("boycott", pk, pk))

    memories_indexed = 0
    pipe_db = root_path / "state" / "pipeline.db"
    if sync_all_from_memories and pipe_db.is_file():
        try:
            con = sqlite3.connect(f"file:{pipe_db.as_posix()}?mode=ro", uri=True)
            try:
                tables = {row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
                rows = con.execute(
                    "SELECT seq_num, chat_row_id, canonical_jid, primary_topic, summary_text, ai_organized_json FROM chat_memories ORDER BY seq_num"
                ).fetchall() if "chat_memories" in tables else []
            finally:
                con.close()
        except sqlite3.Error as exc:
            _LOGGER.warning("chat_memories identity sync unavailable (%s)", exc)
            rows = []
        for seq_num, _chat_row_id, jid, topic, summary, ai_raw in rows:
            try:
                ai_obj = json.loads(str(ai_raw or "{}"))
            except (json.JSONDecodeError, TypeError, ValueError):
                ai_obj = {}
            if not isinstance(ai_obj, dict):
                ai_obj = {}
            safe_summary = _strip_private_pref_pii(str(summary or ""))
            features = _extract_profile_features(
                canonical_jid=str(jid or ""), raw_texts=[safe_summary, str(topic or "")],
                nicknames=[], ai_organized=ai_obj, root=root_path,
            )
            jid_phone = _normalize_phone(str(jid or "").split("@", 1)[0])
            pk = (by_phone.get(jid_phone) or [f"mem:seq:{int(seq_num)}"])[0]
            memory_rows: list[tuple[str, str, str]] = []
            for phone in features.get("phones") or ([jid_phone] if jid_phone else []):
                normalized = _normalize_phone(str(phone))
                if normalized:
                    memory_rows.append(("phone", normalized, pk))
            for nickname in features.get("whatsapp_nicknames") or features.get("nicknames") or []:
                cleaned = _strip_private_pref_pii(str(nickname)).strip().lower()
                if cleaned:
                    memory_rows.append(("nick", cleaned, pk))
            role = str(features.get("role_classification") or "").strip().lower()
            if role and role != "general":
                memory_rows.append(("role", role, pk))
            all_rows.extend(memory_rows)
            memories_indexed += 1

    idb = _open_identity_db(root_path)
    try:
        idb.execute("BEGIN IMMEDIATE;")
        idb.execute("DELETE FROM profile_identities;")
        if all_rows:
            idb.executemany(
                "INSERT OR IGNORE INTO profile_identities(kind, norm_value, profile_key) VALUES (?, ?, ?)", all_rows
            )
        idb.commit()
        index["db_identities_count"] = int(idb.execute("SELECT COUNT(*) FROM profile_identities").fetchone()[0])
    finally:
        idb.close()
    index["memories_indexed"] = memories_indexed
    atomic_write_json(pdir / "identity_index.json", index)
    return index


def upgrade_tracked_smart_profiles(root: str | pathlib.Path) -> dict[str, Any]:
    """Upgrade only existing tracked smart profiles to schema 1.1."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    smart_dir = _profile_dir(root_path, settings) / "smart"
    stats: dict[str, Any] = {"ok": True, "scanned": 0, "upgraded": 0, "already_v11": 0, "md_updated": 0, "errors": []}
    if not smart_dir.is_dir():
        return stats

    memories: list[tuple[Any, ...]] = []
    pipe_db = root_path / "state" / "pipeline.db"
    if pipe_db.is_file():
        try:
            con = sqlite3.connect(f"file:{pipe_db.as_posix()}?mode=ro", uri=True)
            try:
                tables = {row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
                if "chat_memories" in tables:
                    memories = con.execute(
                        "SELECT chat_row_id, canonical_jid, primary_topic, summary_text, ai_organized_json FROM chat_memories"
                    ).fetchall()
            finally:
                con.close()
        except sqlite3.Error as exc:
            _LOGGER.warning("profile upgrade memories unavailable (%s)", exc)

    rules = active_public_rules(root_path)
    for fp in sorted(smart_dir.glob("*.json")):
        stats["scanned"] += 1
        try:
            current = read_json(fp, default={})
            if not isinstance(current, dict):
                stats["errors"].append(f"{fp.name}: profile JSON must be an object")
                continue
            was_v11 = str(current.get("schema_version") or "") == "1.1"
            matching = [row for row in memories if (str(current.get("canonical_jid") or "") and str(row[1] or "") == str(current.get("canonical_jid"))) or (current.get("chat_row_id") and int(row[0] or 0) == int(current.get("chat_row_id") or 0))]
            texts = [str(current.get("summary_ar") or ""), str(current.get("known_summary_ar") or "")]
            ai_objects: list[dict[str, Any]] = []
            for _row_id, _jid, topic, summary, ai_raw in matching:
                texts.extend((str(topic or ""), str(summary or "")))
                try:
                    parsed = json.loads(str(ai_raw or "{}"))
                except (json.JSONDecodeError, TypeError, ValueError):
                    parsed = {}
                if isinstance(parsed, dict):
                    ai_objects.append(parsed)
            combined_ai: dict[str, Any] = {"organized": {}}
            for obj in ai_objects:
                organized = obj.get("organized") if isinstance(obj.get("organized"), dict) else obj
                for key in ("platforms", "game_accounts", "linked_friends", "linked_suppliers"):
                    combined_ai["organized"].setdefault(key, []).extend(organized.get(key) or [])
                if organized.get("preferred_tone"):
                    combined_ai["organized"]["preferred_tone"] = organized["preferred_tone"]
            features = _extract_profile_features(
                canonical_jid=str(current.get("canonical_jid") or ""), raw_texts=texts,
                nicknames=list(current.get("whatsapp_nicknames") or []), ai_organized=combined_ai, root=root_path,
            )
            updated = dict(current)
            updated["schema_version"] = "1.1"
            updated["platforms"] = _normalize_platforms_list([*(current.get("platforms") or []), *(features.get("platforms") or [])])
            for key in ("game_accounts", "linked_friends", "linked_suppliers"):
                values: list[str] = []
                for value in [*(current.get(key) or []), *(features.get(key) or [])]:
                    cleaned, _ = sanitize_public_text(str(value), rules=rules)
                    cleaned = _strip_public_profile_leaks(cleaned)
                    if cleaned and cleaned not in values:
                        values.append(cleaned)
                updated[key] = _clean_linked_entities(values, root=root_path) if key == "linked_suppliers" else values
            tone, _ = sanitize_public_text(str(current.get("preferred_tone") or features.get("preferred_tone") or "unknown"), rules=rules)
            updated["preferred_tone"] = _strip_public_profile_leaks(tone) or "unknown"
            summary, _ = sanitize_public_text(str(updated.get("summary_ar") or ""), rules=rules)
            updated["summary_ar"] = _strip_public_profile_leaks(summary)
            raw_card_parts = [
                f"التصنيف: {updated.get('role_classification') or 'general'}",
                f"المنصات: {' / '.join(updated['platforms']) if updated['platforms'] else 'غير محدد'}",
                f"الدفع: {' / '.join(updated.get('payment_methods') or []) if updated.get('payment_methods') else 'غير محدد'}",
                f"النبرة: {updated['preferred_tone'] or 'unknown'}",
            ]
            if updated.get("governorate"):
                raw_card_parts.append(f"المحافظة: {updated['governorate']}")
            if updated["game_accounts"]:
                raw_card_parts.append(f"حسابات: {', '.join(updated['game_accounts'][:2])}")
            if updated["linked_suppliers"]:
                raw_card_parts.append(f"موردون: {', '.join(updated['linked_suppliers'][:2])}")
            if updated["linked_friends"]:
                raw_card_parts.append(f"أصحاب: {', '.join(updated['linked_friends'][:2])}")
            rebuilt_card = _build_known_card(raw_card_parts, summary_ar=updated["summary_ar"])
            cur_known = str(current.get("known_summary_ar") or "").strip()
            known_source = rebuilt_card if (not cur_known or cur_known.startswith("التصنيف:")) else cur_known
            known, _ = sanitize_public_text(known_source[:_KNOWN_CARD_MAX], rules=rules)
            known = _strip_public_profile_leaks(known)[:_KNOWN_CARD_MAX]
            if updated["summary_ar"] and _norm_link_token(known) == _norm_link_token(updated["summary_ar"]):
                known = "" if _norm_link_token(rebuilt_card) == _norm_link_token(updated["summary_ar"]) else rebuilt_card
            updated["known_summary_ar"] = known
            if updated != current:
                updated["updated_at"] = now_iso()
                atomic_write_json(fp, updated)
                if not was_v11:
                    stats["upgraded"] += 1
            elif was_v11:
                stats["already_v11"] += 1

            md_path = fp.with_suffix(".md")
            raw_rel = f"archive/profiles/raw/{updated.get('profile_key') or fp.stem}.json"
            lines = [
                f"# بروفايل ذكي (ملف 2 قابل للتعديل): `{updated.get('profile_key') or fp.stem}`", "",
                f"- **schema_version:** `{updated['schema_version']}`",
                f"- **ملف الخام المحمي (ملف 1):** `{raw_rel}`",
                f"- **التصنيف:** `{updated.get('role_classification') or 'general'}` | **VIP:** `{updated.get('vip_tier') or 'standard'}`",
                f"- **الألقاب على واتساب:** `{', '.join(updated.get('whatsapp_nicknames') or []) or '-'}`",
                f"- **المنصات:** `{', '.join(updated['platforms']) or '-'}` | **المحافظة:** `{updated.get('governorate') or '-'}`",
                f"- **وسائل الدفع:** `{', '.join(updated.get('payment_methods') or []) or '-'}`",
                f"- **حسابات اللعبة:** `{', '.join(updated['game_accounts']) or '-'}`",
                f"- **أصحاب مرتبطون:** `{', '.join(updated['linked_friends']) or '-'}`",
                f"- **موردون / جروبات:** `{', '.join(updated['linked_suppliers']) or '-'}`",
                f"- **النبرة المفضلة:** `{updated['preferred_tone'] or '-'}`",
                f"- **التفضيلات:** `{', '.join(updated.get('preferences') or []) or '-'}`",
                f"- **يحب:** `{', '.join(updated.get('likes') or []) or '-'}` | **يكره / يتضايق من:** `{', '.join(updated.get('dislikes') or []) or '-'}`",
                f"- **الأرقام المرصودة:** `{', '.join(updated.get('phones') or []) or '-'}`",
                f"- **إيميلات مذكورة:** `{', '.join(updated.get('emails') or []) or '-'}`",
                f"- **بصمات هوية مشفرة:** `{len(updated.get('national_id_hashes') or [])}`",
                f"- **مؤشرات التلاعب / المقاطعة:** `{', '.join(updated.get('risk_flags') or []) or 'سليم'}`",
                f"- **ملخص السياق:** {updated.get('summary_ar') or '-'}",
                f"- **بطاقة عارف عنك:** {updated['known_summary_ar'] or '-'}", "",
            ]
            rendered, _ = sanitize_public_text("\n".join(lines), rules=rules)
            rendered = _strip_public_profile_leaks(rendered)
            if rendered and not rendered.endswith("\n"):
                rendered += "\n"
            old_md = md_path.read_text(encoding="utf-8") if md_path.is_file() else ""
            if rendered != old_md:
                atomic_write_text(md_path, rendered)
                stats["md_updated"] += 1
        except Exception as exc:
            stats["errors"].append(f"{fp.name}: {exc}")
            _LOGGER.warning("smart profile upgrade failed for %s (%s)", fp, exc)
    return stats


def compare_profiles(root: str | pathlib.Path, key_a: str, key_b: str) -> dict[str, Any]:
    """Compare two File-2 Smart Profiles for shared identities, phones, NID hashes, platforms, and fraud cues."""
    pa = get_smart_profile(root, key_a)
    pb = get_smart_profile(root, key_b)
    if not pa or not pb:
        return {"ok": False, "reason": "profile_not_found", "found_a": bool(pa), "found_b": bool(pb)}
    shared_phones = sorted(set(pa.get("phones") or []) & set(pb.get("phones") or []))
    shared_emails = sorted(set(pa.get("emails") or []) & set(pb.get("emails") or []))
    shared_nid_hashes = sorted(set(pa.get("national_id_hashes") or []) & set(pb.get("national_id_hashes") or []))
    shared_plats = sorted(set(pa.get("platforms") or []) & set(pb.get("platforms") or []))
    same_owner_likely = bool(shared_phones or shared_emails or shared_nid_hashes)
    return {
        "ok": True,
        "key_a": key_a,
        "key_b": key_b,
        "same_owner_likely": same_owner_likely,
        "shared_phones": shared_phones,
        "shared_emails": shared_emails,
        "shared_national_id_hashes": shared_nid_hashes,
        "shared_platforms": shared_plats,
        "risk_a": pa.get("risk_flags") or [],
        "risk_b": pb.get("risk_flags") or [],
        "roles": {key_a: pa.get("role_classification"), key_b: pb.get("role_classification")},
    }


def investigate_identity_claim(
    root: str | pathlib.Path,
    *,
    phone: str = "",
    email: str = "",
    username: str = "",
    text_claim: str = "",
) -> dict[str, Any]:
    """
    Cross-reference a secondary phone, friend claim, email, or username against all stored
    immutable/smart profiles and optional read-only pipeline FTS5 history to detect manipulation or boycott ties.
    """
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    pdir = _profile_dir(root_path, settings)
    idx_path = pdir / "identity_index.json"
    idx = read_json(idx_path, default={}) or {}

    raw_query_text = " ".join(x for x in (phone, email, username, text_claim) if x).strip()
    nid_matches = _NID_PATTERN.findall(raw_query_text) or _NID_PATTERN.findall(_normalize_digits(raw_query_text))
    candidate_nid_hashes = {_hash_national_id(nid, root_path) for nid in nid_matches}
    query_text = _strip_hard_secrets(raw_query_text)
    candidate_phones = {_normalize_phone(p) for p in ([_strip_hard_secrets(phone)] + _PHONE_RE.findall(query_text)) if _normalize_phone(p)}
    candidate_emails = {e.lower() for e in ([email] + _EMAIL_RE.findall(query_text)) if e and "@" in e}
    _claim_stop = {
        "انا", "أنا", "من", "على", "في", "رقم", "رقمي", "صاحبي", "صحبي",
        "اخويا", "أخويا", "حساب", "ايميل", "الايميل", "ايميلي", "تبع", "بتاع", "طرف",
        "ده", "دي", "كده", "اللي", "عندي", "معايا", "جاي", "اسمه", "رقمه",
    }
    claim_tokens = {
        tok.lower()
        for tok in re.findall(r"[A-Za-z0-9_\u0621-\u064A]{3,}", text_claim or "")
        if tok.lower() not in _claim_stop and not tok.isdigit()
    }
    candidate_nicks = ({username.strip().lower()} if username.strip() else set()) | claim_tokens

    matched_keys: set[str] = set()
    match_reasons: list[dict[str, str]] = []
    seen_reason: set[tuple[str, str, str]] = set()

    def _add_match(mtype: str, val: str, pk: str) -> None:
        matched_keys.add(pk)
        rk = (mtype, val, pk)
        if rk not in seen_reason:
            seen_reason.add(rk)
            match_reasons.append({"type": mtype, "value": val, "profile_key": pk})

    # Fast O(1) SQLite index lookup across live + archive profiles
    idb_path = root_path / "state" / "identity_index.db"
    if idb_path.is_file():
        icon = sqlite3.connect(f"file:{idb_path.as_posix()}?mode=ro", uri=True)
        icon.execute("PRAGMA busy_timeout=15000;")
        try:
            for ph in sorted(candidate_phones):
                for (pk,) in icon.execute("SELECT profile_key FROM profile_identities WHERE kind='phone' AND norm_value=?", (ph,)).fetchall():
                    _add_match("phone_match", ph, str(pk))
            for em in sorted(candidate_emails):
                for (pk,) in icon.execute("SELECT profile_key FROM profile_identities WHERE kind='email' AND norm_value=?", (em,)).fetchall():
                    _add_match("email_match", em, str(pk))
            for nh in sorted(candidate_nid_hashes):
                for (pk,) in icon.execute("SELECT profile_key FROM profile_identities WHERE kind='nid' AND norm_value=?", (nh,)).fetchall():
                    _add_match("national_id_hash_match", nh, str(pk))
            if candidate_nicks:
                for nk, pk in icon.execute("SELECT norm_value, profile_key FROM profile_identities WHERE kind='nick'").fetchall():
                    if any(len(cn) >= 3 and (cn in str(nk) or str(nk) in cn) for cn in candidate_nicks):
                        _add_match("nickname_match", str(nk), str(pk))
        except sqlite3.Error:
            pass
        finally:
            icon.close()

    # Fallback/complement from archive identity_index.json
    for ph in sorted(candidate_phones):
        for pk in (idx.get("by_phone") or {}).get(ph, []):
            _add_match("phone_match", ph, pk)
    for em in sorted(candidate_emails):
        for pk in (idx.get("by_email") or {}).get(em, []):
            _add_match("email_match", em, pk)
    for nh in sorted(candidate_nid_hashes):
        for pk in (idx.get("by_national_id_hash") or {}).get(nh, []):
            _add_match("national_id_hash_match", nh, pk)
    for nk, pks in (idx.get("by_nickname") or {}).items():
        if any(len(cn) >= 3 and (cn in nk or nk in cn) for cn in candidate_nicks):
            for pk in pks:
                _add_match("nickname_match", nk, pk)

    matched_profiles: list[dict[str, Any]] = []
    risk_summary: set[str] = set()
    for pk in sorted(matched_keys):
        prof = get_smart_profile(root_path, pk)
        if prof:
            for rf in prof.get("risk_flags") or []:
                risk_summary.add(str(rf))
            matched_profiles.append(
                {
                    "profile_key": pk,
                    "role": prof.get("role_classification"),
                    "platforms": prof.get("platforms"),
                    "risk_flags": prof.get("risk_flags"),
                    "summary_ar": str(prof.get("summary_ar") or "")[:200],
                }
            )

    if _BOYCOTT_RE.search(query_text):
        risk_summary.add("boycott_signal")
    if len(candidate_phones) > 1 or _MANIPULATION_RE.search(query_text):
        risk_summary.add("multi_number_or_referral_claim")

    fts_matches: list[dict[str, Any]] = []
    pipe_db = resolve_cfg_path(root_path, settings, "pipeline_db") if "pipeline_db" in settings.get("paths", {}) else (root_path / "state" / "pipeline.db")
    fts_terms: list[str] = []
    for term in sorted(candidate_phones | candidate_emails | claim_tokens):
        safe_toks = re.findall(r"[A-Za-z0-9_\u0621-\u064A]{3,}", term)
        for st in safe_toks:
            q_tok = f'"{st}"'
            if q_tok not in fts_terms:
                fts_terms.append(q_tok)
    if pipe_db.is_file() and fts_terms:
        fts_query = " OR ".join(fts_terms[:6])
        try:
            fcon = sqlite3.connect(f"file:{pipe_db.as_posix()}?mode=ro", uri=True)
            fcon.execute("PRAGMA busy_timeout=15000;")
            fcon.row_factory = sqlite3.Row
            try:
                frows = fcon.execute(
                    """
                    SELECT chat_memories_fts.rowid AS seq_num,
                           COALESCE(m.chat_row_id, 0) AS chat_row_id,
                           chat_memories_fts.canonical_jid,
                           chat_memories_fts.primary_topic,
                           chat_memories_fts.summary_text
                    FROM chat_memories_fts
                    LEFT JOIN chat_memories m ON m.seq_num = chat_memories_fts.rowid
                    WHERE chat_memories_fts MATCH ?
                    LIMIT 5
                    """,
                    (fts_query,),
                ).fetchall()
                for fr in frows:
                    stxt = str(fr["summary_text"] or "")
                    if _BOYCOTT_RE.search(stxt):
                        risk_summary.add("boycott_signal")
                    fts_matches.append(
                        {
                            "seq_num": int(fr["seq_num"]),
                            "chat_row_id": int(fr["chat_row_id"]),
                            "canonical_jid": str(fr["canonical_jid"] or ""),
                            "primary_topic": str(fr["primary_topic"] or ""),
                            "snippet": stxt[:200],
                        }
                    )
            finally:
                fcon.close()
        except sqlite3.Error:
            fts_matches = []

    verdict = "clear"
    if "boycott_signal" in risk_summary:
        verdict = "high_risk_boycott_affiliation"
    elif "multi_account_or_referral_claim" in risk_summary or "multi_number_or_referral_claim" in risk_summary or len(matched_profiles) > 1 or any(m["type"] == "national_id_hash_match" for m in match_reasons):
        verdict = "review_cross_linked_identity"
    elif matched_profiles:
        verdict = "known_profile_linked"
    elif fts_matches:
        verdict = "fts_history_linked"

    return {
        "verdict": verdict,
        "risk_flags": sorted(risk_summary),
        "matched_profiles": matched_profiles,
        "match_reasons": match_reasons,
        "fts_matches": fts_matches,
        "searched_phones": sorted(candidate_phones),
        "searched_emails": sorted(candidate_emails),
    }


def sync_dual_profiles_from_db(
    root: str | pathlib.Path,
    *,
    limit: int = 50,
    only_ai_done: bool = True,
    start_seq_after: int = 0,
    sync_all: bool = False,
) -> dict[str, Any]:
    """
    Create/update File 1 (Immutable Raw) + File 2 (Smart Profile) from read-only pipeline.db + msgstore.db + wa.db
    without acquiring any write locks on pipeline.db (safe while external organizer runs concurrently).
    Supports seq_num cursor pagination (`start_seq_after` / `sync_all=True`) and merged `@lid` chat_row_ids.
    """
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    pipe_db = resolve_cfg_path(root_path, settings, "pipeline_db")
    if not pipe_db.is_file():
        return {"ok": False, "reason": "pipeline_db_missing", "synced": 0}

    ext_w4b = resolve_cfg_path(root_path, settings, "extracted_dir") / "w4b" / "decrypted"
    msg_db = ext_w4b / "msgstore.db"
    wa_db = ext_w4b / "wa.db"

    p_con = sqlite3.connect(f"file:{pipe_db.as_posix()}?mode=ro", uri=True)
    p_con.execute("PRAGMA busy_timeout=15000;")
    p_con.row_factory = sqlite3.Row
    m_con = sqlite3.connect(f"file:{msg_db.as_posix()}?mode=ro", uri=True) if msg_db.is_file() else None
    if m_con is not None:
        m_con.execute("PRAGMA busy_timeout=15000;")
    w_con = sqlite3.connect(f"file:{wa_db.as_posix()}?mode=ro", uri=True) if wa_db.is_file() else None
    if w_con is not None:
        w_con.execute("PRAGMA busy_timeout=15000;")
    created_raw = 0
    updated_smart = 0
    synced_keys: list[str] = []
    truncated_keys: list[str] = []
    next_seq_cursor = int(start_seq_after)
    total_eligible = 0
    has_more = False

    max_entity_bytes = int((settings.get("guards") or {}).get("max_entity_file_bytes", 5242880) or 5242880)
    page_batch = 2000

    try:
        where_parts: list[str] = ["m.seq_num > ?"]
        if only_ai_done:
            where_parts.append(
                "json_valid(m.ai_organized_json) AND COALESCE(json_extract(m.ai_organized_json, '$.status'), '') = 'done'"
            )
        where_sql = "WHERE " + " AND ".join(where_parts)

        cnt_eligible_row = p_con.execute(
            f"SELECT COUNT(*) FROM chat_memories m {where_sql}",
            (int(start_seq_after),),
        ).fetchone()
        total_eligible = int(cnt_eligible_row[0]) if cnt_eligible_row else 0

        # Check if queue_chats has merged_lids_json for joining all merged @lid chat_row_ids
        has_queue_tbl = bool(
            p_con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='queue_chats'").fetchone()
        )
        select_merged = ", COALESCE(q.merged_lids_json, '[]') AS merged_lids_json" if has_queue_tbl else ", '[]' AS merged_lids_json"
        join_sql = "LEFT JOIN queue_chats q ON q.seq_num = m.seq_num" if has_queue_tbl else ""

        batch_lim = max(1, int(limit))
        cursor_seq = int(start_seq_after)
        while True:
            rows = p_con.execute(
                f"""
                SELECT m.seq_num, m.chat_row_id, m.canonical_jid, m.raw_count, m.summary_text, m.ai_organized_json{select_merged}
                FROM chat_memories m
                {join_sql}
                {where_sql}
                ORDER BY m.seq_num ASC
                LIMIT ?
                """,
                (cursor_seq, batch_lim),
            ).fetchall()
            if not rows:
                break

            for r in rows:
                cursor_seq = max(cursor_seq, int(r["seq_num"]))
                next_seq_cursor = cursor_seq
                cid = int(r["chat_row_id"])
                jid = str(r["canonical_jid"] or f"chat_{cid}")
                pk = _safe_key(jid, cid)
                ai_obj = None
                if r["ai_organized_json"]:
                    try:
                        ai_obj = json.loads(str(r["ai_organized_json"]))
                    except Exception:
                        ai_obj = None

                chat_row_ids: list[int] = [cid]
                try:
                    merged_lids = json.loads(str(r["merged_lids_json"] or "[]"))
                    if isinstance(merged_lids, dict):
                        for raw_cid in merged_lids.get("chat_row_ids") or []:
                            mcid = int(raw_cid)
                            if mcid not in chat_row_ids:
                                chat_row_ids.append(mcid)
                    elif isinstance(merged_lids, list):
                        for item in merged_lids:
                            if isinstance(item, dict) and item.get("chat_row_id") is not None:
                                mcid = int(item["chat_row_id"])
                                if mcid not in chat_row_ids:
                                    chat_row_ids.append(mcid)
                            elif isinstance(item, int) and item not in chat_row_ids:
                                chat_row_ids.append(item)
                except Exception:
                    pass

                raw_msgs: list[dict[str, Any]] = []
                latest_tail_msgs: list[dict[str, Any]] = []
                nicknames: list[str] = []
                total_db_msgs = 0
                truncated_by_size = False
                if m_con is not None:
                    try:
                        placeholders = ",".join("?" for _ in chat_row_ids)
                        cnt_row = m_con.execute(
                            f"SELECT COUNT(*) FROM message WHERE chat_row_id IN ({placeholders}) AND text_data IS NOT NULL AND text_data != ''",
                            tuple(chat_row_ids),
                        ).fetchone()
                        total_db_msgs = int(cnt_row[0]) if cnt_row else 0
                        last_id = -1
                        acc_bytes = 0
                        size_budget = max(262144, max_entity_bytes - 65536)
                        while True:
                            m_rows = m_con.execute(
                                f"SELECT _id, from_me, timestamp, text_data FROM message "
                                f"WHERE chat_row_id IN ({placeholders}) AND _id > ? ORDER BY _id ASC LIMIT ?",
                                (*chat_row_ids, last_id, page_batch),
                            ).fetchall()
                            if not m_rows:
                                break
                            for mr in m_rows:
                                last_id = max(last_id, int(mr[0]))
                                if not mr[3]:
                                    continue
                                msg_obj = {"msg_id": int(mr[0]), "from_me": bool(mr[1]), "timestamp": int(mr[2] or 0), "text_data": str(mr[3] or "")}
                                est_b = len(msg_obj["text_data"].encode("utf-8")) + 96
                                if acc_bytes + est_b > size_budget and raw_msgs:
                                    truncated_by_size = True
                                    break
                                raw_msgs.append(msg_obj)
                                acc_bytes += est_b
                            if truncated_by_size or len(m_rows) < page_batch:
                                break
                        raw_msgs.sort(key=lambda it: (int(it.get("timestamp", 0)), int(it.get("msg_id", 0))))
                        if truncated_by_size:
                            tail_rows = m_con.execute(
                                f"SELECT _id, from_me, timestamp, text_data FROM message "
                                f"WHERE chat_row_id IN ({placeholders}) AND text_data IS NOT NULL AND text_data != '' "
                                f"ORDER BY _id DESC LIMIT 200",
                                tuple(chat_row_ids),
                            ).fetchall()
                            latest_tail_msgs = [
                                {"msg_id": int(mr[0]), "from_me": bool(mr[1]), "timestamp": int(mr[2] or 0), "text_data": str(mr[3] or "")}
                                for mr in reversed(tail_rows)
                            ]
                        for c_item in chat_row_ids:
                            subj_row = m_con.execute("SELECT subject FROM chat WHERE _id = ?", (c_item,)).fetchone()
                            if subj_row and subj_row[0] and str(subj_row[0]) not in nicknames:
                                nicknames.append(str(subj_row[0]))
                    except sqlite3.Error:
                        raw_msgs = []
                if w_con is not None and jid:
                    try:
                        w_row = w_con.execute(
                            "SELECT display_name, wa_name FROM wa_contacts WHERE jid = ? LIMIT 1",
                            (jid,),
                        ).fetchone()
                        if w_row:
                            for wn in w_row:
                                if wn and str(wn).strip() and str(wn).strip() not in nicknames:
                                    nicknames.append(str(wn).strip())
                    except sqlite3.Error:
                        pass
                if not raw_msgs:
                    raw_msgs = [{"msg_id": 0, "from_me": False, "timestamp": 0, "text_data": str(r["summary_text"] or "")}]

                if truncated_by_size:
                    truncated_keys.append(pk)

                raw_res = ensure_immutable_raw_profile(
                    root_path,
                    profile_key=pk,
                    chat_row_id=cid,
                    canonical_jid=jid,
                    raw_messages=raw_msgs,
                    source_meta={
                        "seq_num": int(r["seq_num"]),
                        "raw_count": int(r["raw_count"] or 0),
                        "total_messages_in_db": total_db_msgs or len(raw_msgs),
                        "truncated_by_file_cap": truncated_by_size,
                        "sync_completeness": "truncated_by_file_cap" if truncated_by_size else "complete",
                        "merged_chat_row_ids": chat_row_ids,
                    },
                )
                if raw_res.get("action") == "created":
                    created_raw += 1

                if latest_tail_msgs:
                    seen_mid = {(int(m.get("msg_id", 0)), int(m.get("timestamp", 0))) for m in raw_msgs}
                    feature_msgs = list(raw_msgs) + [m for m in latest_tail_msgs if (int(m.get("msg_id", 0)), int(m.get("timestamp", 0))) not in seen_mid]
                else:
                    feature_msgs = raw_msgs
                feats = _extract_profile_features(
                    canonical_jid=jid,
                    raw_texts=[m["text_data"] for m in feature_msgs],
                    nicknames=nicknames,
                    ai_organized=ai_obj,
                    root=root_path,
                )
                upsert_smart_profile(
                    root_path,
                    profile_key=pk,
                    updates={
                        "chat_row_id": cid,
                        "canonical_jid": jid,
                        "whatsapp_nicknames": nicknames,
                        "interactions_count": int(r["raw_count"] or total_db_msgs or len(raw_msgs)),
                        **feats,
                    },
                )
                updated_smart += 1
                synced_keys.append(pk)

            if not sync_all or len(rows) < batch_lim:
                break

        rem_row = p_con.execute(
            f"SELECT COUNT(*) FROM chat_memories m {where_sql}",
            (next_seq_cursor,),
        ).fetchone()
        remaining_after = int(rem_row[0]) if rem_row else 0
        has_more = remaining_after > 0
    finally:
        if w_con is not None:
            w_con.close()
        if m_con is not None:
            m_con.close()
        p_con.close()

    idx = rebuild_identity_index(root_path)
    return {
        "ok": True,
        "synced": len(synced_keys),
        "raw_created": created_raw,
        "smart_updated": updated_smart,
        "profiles_total": idx["profiles_total"],
        "boycott_flagged": len(idx["boycott_profiles"]),
        "next_seq_cursor": next_seq_cursor,
        "has_more": has_more,
        "total_eligible": total_eligible,
        "truncated_profiles": truncated_keys,
    }
