# -*- coding: utf-8 -*-
"""Topic Dossier synchronization and INDEX / HANDOFF / PROGRESS / RESUME rendering engine."""

from __future__ import annotations

import pathlib
from typing import Any

from engines.store import (
    atomic_write_json,
    atomic_write_text,
    load_settings,
    now_iso,
    read_json,
    resolve_cfg_path,
)


def render_dossier_markdown(dossier: dict[str, Any], settings: dict[str, Any]) -> str:
    """Render a dossier JSON payload into clean RTL Markdown using configured sections."""
    lines = [
        f"# دوسيه: {dossier['title']} (`{dossier['slug']}`)",
        "",
        f"> **الحالة:** `{dossier.get('status', 'ACTIVE')}` | **آخر تحديث:** `{dossier.get('updated_at', '-')}`",
        f"> **الوصف:** {dossier.get('summary', '')}",
        "",
        "---",
        "",
    ]
    sections = dossier.get("sections", {})
    for sec_cfg in settings.get("dossier_sections", []):
        key = sec_cfg["key"]
        title_ar = sec_cfg["title_ar"]
        desc_ar = sec_cfg.get("description_ar", "")
        entries = sections.get(key, [])
        lines.append(f"## {title_ar}")
        if desc_ar:
            lines.append(f"_{desc_ar}_")
        lines.append("")
        if not entries:
            lines.append("- _(لا توجد عناصر مسجلة في هذه الخانة بعد)_")
        else:
            for item in entries:
                if isinstance(item, dict):
                    eid = item.get("entry_id", "")
                    src = item.get("source", "")
                    ts = item.get("timestamp", "")
                    txt = item.get("text", "")
                    meta = " | ".join(x for x in (eid, ts, src) if x)
                    suffix = f" `[{meta}]`" if meta else ""
                    lines.append(f"- {txt}{suffix}")
                else:
                    lines.append(f"- {item}")
        lines.extend(["", "---", ""])
    return "\n".join(lines)


def upsert_dossier(
    root: str | pathlib.Path,
    *,
    slug: str,
    title: str,
    summary: str,
    sections: dict[str, list[dict[str, str] | str]],
    status: str = "ACTIVE",
) -> dict[str, Any]:
    """Create or update a Topic Dossier (.json + .md) validating section keys from settings."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    dossiers_dir = resolve_cfg_path(root_path, settings, "dossiers_dir")
    dossiers_dir.mkdir(parents=True, exist_ok=True)

    allowed_keys = [s["key"] for s in settings.get("dossier_sections", [])]
    normalized_sections: dict[str, list[Any]] = {}
    for key in allowed_keys:
        normalized_sections[key] = list(sections.get(key, []))

    unknown_keys = [k for k in sections if k not in allowed_keys]
    if unknown_keys:
        raise ValueError(f"Unknown dossier section(s): {unknown_keys}. Allowed: {allowed_keys}")

    ts = now_iso()
    payload = {
        "schema_version": "1.0",
        "slug": slug,
        "title": title,
        "summary": summary,
        "status": status,
        "updated_at": ts,
        "sections": normalized_sections,
    }
    json_path = dossiers_dir / f"{slug}.json"
    md_path = dossiers_dir / f"{slug}.md"
    atomic_write_json(json_path, payload)
    atomic_write_text(md_path, render_dossier_markdown(payload, settings))
    return {"slug": slug, "json_path": str(json_path), "md_path": str(md_path)}


def ensure_knowledge_schemas(root: str | pathlib.Path) -> list[str]:
    """Create empty structured schemas for post-extraction FAQ/audit/pricing/context mining."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    km = settings.get("knowledge_mining", {})
    defaults = {
        "faq_file": {
            "schema_version": "1.0",
            "description": "الأسئلة المتكررة المستخرجة من آلاف شاتات واتساب وتصنيفاتها",
            "patterns": [],
        },
        "owner_reply_audit_file": {
            "schema_version": "1.0",
            "description": "مراجعة ردود صاحب الحساب أو الموظف: السؤال، الرد الفعلي، التقييم (صح/غلط)، والرد القياسي المعتمد",
            "audits": [],
        },
        "pricing_history_file": {
            "schema_version": "1.0",
            "description": "استخراج تاريخ الأسعار المتداولة حسب المنصة (PS/PC/Xbox) ونوع الطرف (عميل/تاجر/مورد)",
            "records": [],
        },
        "session_context_file": {
            "schema_version": "1.0",
            "description": "بنية السياق والجلسات لكل كيان ID لاستدعائها قبل أي رد بالذكاء الاصطناعي",
            "active_sessions": {},
        },
    }
    created: list[str] = []
    for key, payload in defaults.items():
        rel = km.get(key)
        if not rel:
            continue
        target = (root_path / rel).resolve()
        target.relative_to(root_path)
        if not target.is_file():
            atomic_write_json(target, payload)
            created.append(rel)
    return created


def sync_index_and_handoff(root: str | pathlib.Path, *, next_steps: list[str] | None = None) -> dict[str, Any]:
    """Rebuild INDEX.md, HANDOFF.md, PROGRESS.md, and RESUME.md dynamically from live state."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)

    dossiers_dir = resolve_cfg_path(root_path, settings, "dossiers_dir")
    qa_state = read_json(resolve_cfg_path(root_path, settings, "qa_log_json"), default={"turns": []})
    dec_state = read_json(resolve_cfg_path(root_path, settings, "decisions_json"), default={"decisions": []})
    reg_state = read_json(resolve_cfg_path(root_path, settings, "registry_json"), default={"entities": {}})
    tools_state = read_json(resolve_cfg_path(root_path, settings, "tools_json"), default={"tools": []})

    dossier_cards: list[dict[str, Any]] = []
    if dossiers_dir.is_dir():
        for jf in sorted(dossiers_dir.glob("*.json")):
            dossier_cards.append(read_json(jf))

    ts = now_iso()
    turns_count = len(qa_state.get("turns", []))
    decs_count = len(dec_state.get("decisions", []))
    ents_count = len(reg_state.get("entities", {}))
    tools_count = len(tools_state.get("tools", []))

    idx_lines = [
        "# الفهرس الحي لمشروع WhatsApp Bridge Concept (`INDEX`)",
        "",
        "> أي وكيل أو جلسة جديدة تبدأ بالقراءة من `AGENTS.md` ثم `RESUME.md` ثم `INDEX.md` و`DECISIONS_HISTORY.md`.",
        "",
        "## 📊 نبض المشروع الآن",
        f"- **جولات رايح جاي الحرفية الكاملة:** `{turns_count}` ([CONVERSATION_QA.md](CONVERSATION_QA.md))",
        f"- **القرارات المسجلة (الأقدم فوق ← الأحدث تحت):** `{decs_count}` ([DECISIONS_HISTORY.md](DECISIONS_HISTORY.md))",
        f"- **كتالوج الأدوات والمشاريع المرجعية (`GitHub/Reddit/HN`):** `{tools_count}` أداة ([TOOLS_AND_REFERENCES.md](TOOLS_AND_REFERENCES.md))",
        f"- **الحسابات والجروبات المصنفة بـ ID:** `{ents_count}` ([archive/ARCHIVE_INDEX.md](archive/ARCHIVE_INDEX.md))",
        f"- **الدوسيهات الموضوعية الحية:** `{len(dossier_cards)}` في `dossiers/`",
        f"- **الدليل الشامل للمشروع:** [AGENTS.md](AGENTS.md) | **البرومبتات:** [PROMPTS_PACK.md](PROMPTS_PACK.md)",
        f"- **التقدم والاستئناف:** [PROGRESS.md](PROGRESS.md) | [RESUME.md](RESUME.md) | [HANDOFF.md](HANDOFF.md)",
        f"- **آخر مزامنة:** `{ts}`",
        "",
        "## 📂 الدوسيهات الموضوعية (`dossiers/`)",
        "",
    ]
    for card in dossier_cards:
        secs = card.get("sections", {})
        c_conf = len(secs.get("confirmed", []))
        c_open = len(secs.get("open_decisions", []))
        c_clar = len(secs.get("needs_clarification", []))
        c_rej = len(secs.get("rejected", []))
        idx_lines.append(
            f"- **[{card['title']}](dossiers/{card['slug']}.md)** (`{card['slug']}.json`) — "
            f"مؤكد: `{c_conf}` | مفتوح: `{c_open}` | يحتاج توضيح: `{c_clar}` | مستبعد: `{c_rej}`"
        )

    idx_lines.extend([
        "",
        "## ⚙️ المحركات والحراس والاختبارات",
        "- **مصدر الحقيقة الواحد (`Zero Hardcoding`):** [config/settings.json](config/settings.json)",
        "- **المحركات (`engines/`):** `store.py`, `qa_logger.py`, `decision_ledger.py`, `entity_manager.py`, `decision_arbiter.py`, `tools_catalog.py`, `dossier_sync.py`",
        "- **الحراس (`guards/`):** `integrity_guard.py`",
        "- **الواجهة الموحدة:** `python -X utf8 cli.py verify`",
    ])
    atomic_write_text(resolve_cfg_path(root_path, settings, "index_md"), "\n".join(idx_lines))

    steps = next_steps or [
        "استكمال باقي فويسات زيزو عن تفاصيل دورة الشغل (الشراء، البيع، التحويلات، الأسعار) وتسجيلها حرفياً في `CONVERSATION_QA.md`.",
        "الالتزام بالبحث الخارجي (`GitHub / Reddit / Hacker News`) في كل رسالة وتحديث `TOOLS_AND_REFERENCES.md`.",
        "التحقق من إمكانية تفعيل النسخة المشفرة `64-digit key` على الموبايل قبل بدء المرحلة الثانية (سحب آمن قراءة فقط ثم تطبيق خط التحليل والمحكم المزدوج `Gemini Decision 1 + Jev AI`).",
    ]

    handoff_lines = [
        "# كوبري التسليم واستئناف الجلسات (`HANDOFF`)",
        "",
        f"> **آخر تحديث:** `{ts}` | **المرحلة الحالية:** المرحلة 1 — الذاكرة الحرفية + المحرك المزدوج + الكتالوج + الحراس جاهزة (ممنوع لمس الموبايل قبل إشارة زيزو).",
        "",
        "## ✅ ما تم بناؤه وتحقق منه",
        f"- سجل **رايح جاي** الحرفي الكامل بلا أي اختصار (`{turns_count}` جولات في [CONVERSATION_QA.md](CONVERSATION_QA.md)).",
        f"- سجل القرارات التاريخي (الأقدم فوق + Snapshots + Rollback) بعدد **{decs_count}** قرارات في [DECISIONS_HISTORY.md](DECISIONS_HISTORY.md).",
        f"- محرك القرارات المزدوج (`engines/decision_arbiter.py`) يربط `Gemini Decision 1` + `Jev AI` + `Arbiter LLM`.",
        f"- كتالوج الأدوات المرجعية ({tools_count} أداة مجانية ومفتوحة ومدفوعة) في [TOOLS_AND_REFERENCES.md](TOOLS_AND_REFERENCES.md).",
        f"- هياكل استخلاص الأسئلة المتكررة ومراجعة ردود المالك والأسعار في `archive/knowledge/`.",
        "",
        "## 🚧 قيود وممنوعات ملزمة لأي وكيل قادم",
        "- **ممنوع** اختصار كلام زيزو أو رد الوكيل داخل `CONVERSATION_QA.md` — يُحفظ حرفياً بالكامل.",
        "- **ممنوع** استخدام `Whisper` (`faster_whisper` / `openai-whisper`) — التفريغ بـ Gemini فقط.",
        "- **ممنوع** الرد من الذاكرة فقط عند سؤال عن أدوات أو مشاريع — لازم بحث حي في GitHub/Reddit/Hacker News وتحديث الكتالوج.",
        "- **ممنوع** التصدير اليدوي أو المكتبات غير الرسمية (`Baileys` / `whatsapp-web.js`) أو حذف قرارات قديمة.",
        "- **ممنوع** لمس موبايل زيزو أو سحب بيانات قبل موافقته الصريحة.",
        "",
        "## 🚀 الخطوات التالية",
    ]
    for idx, st in enumerate(steps, 1):
        handoff_lines.append(f"{idx}. {st}")

    atomic_write_text(resolve_cfg_path(root_path, settings, "handoff_md"), "\n".join(handoff_lines))

    if "progress_md" in settings.get("paths", {}):
        prog_lines = [
            "# متابعة تقدم المشروع (`PROGRESS`)",
            "",
            f"> **آخر تحديث:** `{ts}`",
            "",
            "## 🗺️ خريطة المراحل",
            "- **المرحلة 1 — الأساسيات والذاكرة والكتالوج والحراس:** ✅ مكتملة",
            "  - هيكل ديناميكي `config/settings.json` بدون ثوابت.",
            f"  - سجل رايح جاي الحرفي الكامل (`{turns_count}` جولات).",
            f"  - سجل قرارات تاريخي بترتيب الأقدم فوق + Snapshots + Rollback (`{decs_count}` قرارات).",
            "  - نظام تصنيف العملاء/التجار/الموردين/الجروبات بـ ID تسلسلي ثابت.",
            "  - محرك الإجماع المزدوج `Gemini Decision 1 + Jev AI + Arbiter`.",
            f"  - كتالوج أدوات GitHub/Reddit/HN ({tools_count} أداة) + حزمة البرومبتات `PROMPTS_PACK.md`.",
            "- **المرحلة 2 — استكمال تفاصيل البزنس من فويسات زيزو:** 🔄 جارية (بانتظار بقية كلام زيزو)",
            "- **المرحلة 3 — السحب الآمن من أندرويد (64-digit E2EE + ADB + wa-crypt-tools/Exporter):** ⏳ مؤجلة بموافقة زيزو",
            "- **المرحلة 4 — خط التفريغ والصور + تعدين FAQ/الأسعار/ردود المالك + ربط الـ CRM:** ⏳ مجدولة بعد السحب",
            "- **المرحلة 5 — استعادة موردين تويتر والأجانب والبحث بالذكاء الاصطناعي:** ⏳ مجدولة",
        ]
        atomic_write_text(resolve_cfg_path(root_path, settings, "progress_md"), "\n".join(prog_lines))

    if "resume_md" in settings.get("paths", {}):
        resume_lines = [
            "# بطاقة الاستئناف الفوري للجلسة (`RESUME`)",
            "",
            f"> **تاريخ اللقطة:** `{ts}` | لو الجلسة انقطعت أو فتح وكيل جديد المجلد ده — نفّذ القائمة دي بالترتيب فوراً:",
            "",
            "## 1️⃣ ترتيب القراءة الإلزامي (في 30 ثانية)",
            "1. اقرأ [AGENTS.md](AGENTS.md) لفهم الصورة الكاملة والقواعد والممنوعات.",
            "2. اقرأ [PROGRESS.md](PROGRESS.md) و[HANDOFF.md](HANDOFF.md) لمعرفة أين وقفنا.",
            "3. اقرأ [DECISIONS_HISTORY.md](DECISIONS_HISTORY.md) (قسم *القرارات الفعّالة حالياً*) + أحدث جولة في [CONVERSATION_QA.md](CONVERSATION_QA.md).",
            "4. راجع [TOOLS_AND_REFERENCES.md](TOOLS_AND_REFERENCES.md) والـ `dossiers/` قبل اقتراح أي أداة.",
            "",
            "## 2️⃣ أوامر الفحص والمزامنة الجاهزة",
            "```powershell",
            "python -X utf8 D:\\WhatsApp_Bridge_Concept\\cli.py verify",
            "python -X utf8 -m unittest discover -s D:\\WhatsApp_Bridge_Concept\\tests -v",
            "```",
            "",
            "## 3️⃣ بانتظار المالك الآن",
            "- استكمال باقي فويسات وتفاصيل بيزنس `FC 26` والتحويلات من زيزو لتسجيلها حرفياً ثم الانتقال لمرحلة السحب الآمن.",
        ]
        atomic_write_text(resolve_cfg_path(root_path, settings, "resume_md"), "\n".join(resume_lines))

    return {
        "dossiers": len(dossier_cards),
        "turns": turns_count,
        "decisions": decs_count,
        "entities": ents_count,
        "tools": tools_count,
    }
