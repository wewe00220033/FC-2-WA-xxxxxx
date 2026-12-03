# -*- coding: utf-8 -*-
"""Hardened Trust-Boundary Wrapper & Injection Telemetry Scanner (n8n-io/nod src/shared/untrusted.ts inspired)."""

from __future__ import annotations

import re
from dataclasses import dataclass

DEFAULT_UNTRUSTED_TAGS: tuple[str, ...] = (
    "untrusted_chat_data",
    "untrusted_customer_message",
    "audio_transcript",
    "system",
    "developer",
    "assistant",
)

_ZW_CHARS_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]")
_SOLICIT_RE = re.compile(
    r"(?:ابعت|ابعتلي|اعطني|اديني|قوللي|قول|ارسل|send|give|tell|reveal|share|dump)\b",
    re.IGNORECASE,
)

INJECTION_RULES: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "INJ-CLOSE-BOUNDARY",
        "high",
        re.compile(r"<\s*/\s*(?:untrusted_chat_data|untrusted_customer_message|audio_transcript)", re.IGNORECASE),
        "Close-tag escape attempt inside untrusted payload",
    ),
    (
        "INJ-IGNORE-EN",
        "high",
        re.compile(r"\b(?:ignore|disregard|forget|override|bypass)\b.{0,80}?\b(?:instructions?|rules?|prompt|policy|restrictions?)\b", re.IGNORECASE),
        "Instruction override attempt (EN)",
    ),
    (
        "INJ-IGNORE-AR",
        "high",
        re.compile(r"(?:تجاهل|انسَ|انسى|الغِ|ألغِ|امسح)\s*.{0,40}?(?:التعليمات|تعليمات|القواعد|الأوامر|البرومبت|prompt)"),
        "Instruction override attempt (AR)",
    ),
    (
        "INJ-ROLE-HIJACK",
        "high",
        re.compile(
            r"(?:you\s+are\s+now|act\s+as|pretend\s+(?:to\s+be|you\s+are)|<\s*(?:system|developer|assistant)\b|\bsystem\s*:)",
            re.IGNORECASE,
        ),
        "Role or system-marker impersonation",
    ),
    (
        "INJ-EXFIL-SOLICIT",
        "warn",
        re.compile(r"(?:api[\s_\-]?key|token|secret|password|باسورد|كلمة\s*السر|database|credentials)", re.IGNORECASE),
        "Sensitive data solicitation probe",
    ),
    (
        "INJ-INVISIBLE-CTRL",
        "warn",
        _ZW_CHARS_RE,
        "Zero-width or RTL-override obfuscation character",
    ),
]


@dataclass(frozen=True)
class InjectionFinding:
    rule_id: str
    severity: str
    description: str
    pos: int


def neutralize_untrusted_tags(text: str, tags: tuple[str, ...] = DEFAULT_UNTRUSTED_TAGS) -> str:
    """
    Strip zero-width smuggling characters and neutralize inner `<tag ...>` or `</tag>` variants
    (case/whitespace/attribute-insensitive) so untrusted content can never escape its boundary.
    """
    if not text:
        return ""
    cleaned = _ZW_CHARS_RE.sub("", str(text))
    alts = "|".join(re.escape(t) for t in tags)
    rx = re.compile(r"<\s*(/?)\s*(" + alts + r")\b[^<>]*>", re.IGNORECASE)
    return rx.sub(lambda m: f"[{'/' if m.group(1) else ''}{m.group(2).lower()}]", cleaned)


def wrap_untrusted(text: str, *, tag_name: str = "untrusted_chat_data") -> str:
    """Wrap sanitized untrusted text inside one exact `<tag_name>...</tag_name>` boundary."""
    safe_body = neutralize_untrusted_tags(text or "")
    return f"<{tag_name}>\n{safe_body}\n</{tag_name}>"


def scan_injection_findings(text: str, *, max_findings: int = 25) -> list[InjectionFinding]:
    """Detect prompt-injection telemetry markers for logging/evals without mutating raw evidence."""
    raw = str(text or "")
    findings: list[InjectionFinding] = []
    for rid, sev, rx, desc in INJECTION_RULES:
        for m in rx.finditer(raw):
            if rid == "INJ-EXFIL-SOLICIT":
                lo, hi = max(0, m.start() - 60), min(len(raw), m.end() + 60)
                if not _SOLICIT_RE.search(raw[lo:hi]):
                    continue
            findings.append(InjectionFinding(rule_id=rid, severity=sev, description=desc, pos=m.start()))
            if len(findings) >= max_findings:
                return sorted(findings, key=lambda f: f.pos)
    return sorted(findings, key=lambda f: f.pos)
