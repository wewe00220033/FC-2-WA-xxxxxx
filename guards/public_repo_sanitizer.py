# -*- coding: utf-8 -*-
"""Surgical Public Repo Sanitizer (Shield -> Redact -> Restore) without breaking operational IDs."""

from __future__ import annotations

import pathlib
import re
from typing import NamedTuple

# Identifiers & domain constants that MUST NEVER be corrupted during redaction
SHIELD_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\bchat_\d+\b"),
    re.compile(r"\bWA-\d{4,}\b"),
    re.compile(r"\bDEC-\d{2,}\b"),
    re.compile(r"\b(?:g|SK|FCT)-\d{3,6}\b|\bg_\d{3}\b"),
    re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?)?\b"),
    # Protect standalone 4-digit years only when not immediately followed by a cash currency token
    re.compile(r"\b(?:19|20)\d{2}\b(?!\s*(?:جنيه|جنيها|جنيهات|ج\.?م\.?|EGP|L\.?E\.?|USD|\$|£|€))", re.IGNORECASE),
    re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:K|M|B)\b", re.IGNORECASE),
    re.compile(r"\b(?:FC\s*2\d|EA\s*FC|FUT\s*\d*|PS[345]|PlayStation\s*[345]?|Xbox(?:\s*(?:One|Series))?)\b", re.IGNORECASE),
    re.compile(r"\bv\d+\.\d+(?:\.\d+)?\b"),
    re.compile(r"\b(?=[0-9a-f]*[a-f])[0-9a-f]{7,64}\b"),
]

_FB_PUBLIC_SECTIONS = (
    "pages|groups|watch|share|events|photo\\.php|reel|videos?|hashtag|"
    "permalink|story\\.php|marketplace|login|help|p/|biz/|search"
)

REDACT_RULES: list[tuple[str, re.Pattern[str], str]] = [
    ("citation_tag", re.compile(r"<citation\b[^>]*>.*?</citation>|</?(?:badge|AsyncImage|row|col|card|metric|citation)\b[^>]*>", re.IGNORECASE | re.DOTALL), ""),
    ("facebook_link", re.compile(rf"https?://(?:www\.|m\.)?(?:facebook|fb)\.com/(?!(?:{_FB_PUBLIC_SECTIONS}))[^\s\"'<>]+", re.IGNORECASE), "[REDACTED_SOCIAL_LINK]"),
    ("national_id", re.compile(r"(?<!\d)[23]\d{13}(?!\d)"), "[REDACTED_NATIONAL_ID]"),
    ("token", re.compile(r"\b(?:sk-[A-Za-z0-9_-]{8,}|AIza[0-9A-Za-z_-]{20,}|gh[pousr]_[A-Za-z0-9]{16,}|github_pat_[A-Za-z0-9_]{20,}|\d{8,11}:AA[A-Za-z0-9_-]{25,})\b"), "[REDACTED_TOKEN]"),
    ("email", re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@(?!s\.whatsapp\.net\b|g\.us\b|lid\b)[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?![A-Za-z0-9.-])", re.IGNORECASE), "[REDACTED_EMAIL]"),
    ("credential", re.compile(r"(\b(?:password|passwd|pwd|pass)\b\s*[:=]\s*)(?!\[REDACTED_)[^\s,;#\"'<>]{3,}|((?:باسورد|الباسورد|كلمة\s*السر)\s*[:=]\s*)(?!\[REDACTED_)[^\s,;#\"'<>]{3,}", re.IGNORECASE), "[REDACTED_CREDENTIAL]"),
    ("phone_mention", re.compile(r"(?<!\w)@20\d{9,13}(?!\w)"), "[REDACTED_PHONE]"),
    ("egy_mobile", re.compile(r"(?<!\w)(?:\+?20[\s\-]?)?0?1[0125][\d\-\s]{8,10}(?!\w)"), "[REDACTED_PHONE]"),
    ("cash_price", re.compile(r"(?<![\w.])\d[\d,.\u066b\u066c]*\s*(?:جنيه(?:اً|ا|ات)?|ج\.?\s*م\.?|EGP|L\.?\s*E\.?|USD|\$|£|€)\b", re.IGNORECASE), "[REDACTED_PRICE]"),
    ("cash_price_prefix", re.compile(r"\b(?:EGP|USD|LE|جنيه)\s*[:=]?\s*\d[\d,]*(?:\.\d+)?(?!\s*[KkMm]\b)", re.IGNORECASE), "[REDACTED_PRICE]"),
    ("colloquial_cash_price", re.compile(r"(\bب\s+)\d{3,5}\b(?!\s*[KkMm]\b)"), "[REDACTED_PRICE]"),
]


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
    return out, held


def _unshield(text: str, held: list[str]) -> str:
    return re.sub(r"\x00SH(\d+)LD\x00", lambda m: held[int(m.group(1))] if int(m.group(1)) < len(held) else m.group(0), text)


def _apply_rule(rule_id: str, rx: re.Pattern[str], repl: str, text: str) -> tuple[str, int]:
    if rule_id in {"credential", "colloquial_cash_price"}:
        cnt = 0

        def _crepl(m: re.Match[str]) -> str:
            nonlocal cnt
            cnt += 1
            if rule_id == "colloquial_cash_price":
                return (m.group(1) or "") + "[REDACTED_PRICE]"
            prefix = m.group(1) or m.group(2) or ""
            return prefix + "[REDACTED_CREDENTIAL]"

        return rx.sub(_crepl, text), cnt
    return rx.subn(repl, text)


def sanitize_public_text(text: str) -> tuple[str, list[SanitizeHit]]:
    """Shield operational identifiers first, then redact PII/prices/citations cleanly, then restore."""
    if not text:
        return "", []
    shielded, held = _shield(text)
    hits: list[SanitizeHit] = []
    cur = shielded
    for rule_id, rx, repl in REDACT_RULES:
        for m in rx.finditer(cur):
            hits.append(SanitizeHit(rule_id=rule_id, start=m.start(), sample_redacted=repl or "[STRIPPED]"))
        cur, _ = _apply_rule(rule_id, rx, repl, cur)
    cur = re.sub(r"\n{3,}", "\n\n", cur)
    return _unshield(cur, held), hits


def sanitize_public_archive_files(root: str | pathlib.Path, *, apply: bool = False) -> dict[str, object]:
    """Scan (and optionally sanitize) `archive/transcripts/*.md` and `archive/knowledge/*.json` safely."""
    root_path = pathlib.Path(root).resolve()
    targets: list[pathlib.Path] = []
    t_dir = root_path / "archive" / "transcripts"
    k_dir = root_path / "archive" / "knowledge"
    if t_dir.is_dir():
        targets.extend(sorted(t_dir.glob("*.md")))
    for fname in ("smart_qa_playbook.json", "zizo_persona_style.json"):
        fp = k_dir / fname
        if fp.is_file():
            targets.append(fp)

    findings: list[dict[str, object]] = []
    modified_files: list[str] = []
    for fp in targets:
        raw = fp.read_text(encoding="utf-8")
        cleaned, hits = sanitize_public_text(raw)
        if hits or cleaned != raw:
            rel = fp.relative_to(root_path).as_posix()
            findings.append({"file": rel, "hits": len(hits), "rules": sorted({h.rule_id for h in hits})})
            if apply and cleaned != raw:
                fp.write_text(cleaned, encoding="utf-8")
                modified_files.append(rel)

    return {
        "checked_files": len(targets),
        "files_with_findings": len(findings),
        "modified_files": modified_files,
        "findings": findings,
    }
