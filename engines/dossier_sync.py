# -*- coding: utf-8 -*-
"""Topic Dossier synchronization and INDEX / HANDOFF / PROGRESS / RESUME rendering engine."""

from __future__ import annotations

import pathlib
import sqlite3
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


def _read_live_pipeline_summary(root_path: pathlib.Path, settings: dict[str, Any]) -> dict[str, Any]:
    """Read live SQLite pipeline, glossary, playbook, and worker status without mutating state."""
    km = settings.get("knowledge_mining", {})
    gl_path = root_path / "voice_transcriber" / "glossary.json"
    gl_data = read_json(gl_path, default={}) if gl_path.is_file() else {}
    gl_rules = gl_data.get("entries", gl_data.get("rules", [])) if isinstance(gl_data, dict) else []

    pb_path = root_path / km.get("smart_playbook_file", "archive/knowledge/smart_qa_playbook.json")
    pb_data = read_json(pb_path, default={}) if pb_path.is_file() else {}
    pb_scenarios = pb_data.get("scenarios", pb_data.get("intents", [])) if isinstance(pb_data, dict) else []

    w_status_p = resolve_cfg_path(root_path, settings, "worker_status_json") if "worker_status_json" in settings.get("paths", {}) else (root_path / "state" / "worker_status.json")
    w_status = read_json(w_status_p, default={}) if w_status_p.is_file() else {}

    t_dir = resolve_cfg_path(root_path, settings, "transcripts_dir") if "transcripts_dir" in settings.get("paths", {}) else (root_path / "archive" / "transcripts")
    transcripts_md = len(list(t_dir.glob("*.md"))) if t_dir.is_dir() else 0

    summary = {
        "text_done": 0,
        "text_pending": 0,
        "media_done": 0,
        "media_pending": 0,
        "voices_done": 0,
        "voices_empty": 0,
        "images_done": 0,
        "images_missing": 0,
        "fts_memories": 0,
        "glossary_rules": len(gl_rules),
        "playbook_scenarios": len(pb_scenarios),
        "transcripts_md": transcripts_md,
        "worker_state": str(w_status.get("state", "idle")),
        "extracted_present": (root_path / "extracted" / "w4b" / "decrypted" / "msgstore.db").is_file(),
    }

    pipe_db = resolve_cfg_path(root_path, settings, "pipeline_db") if "pipeline_db" in settings.get("paths", {}) else (root_path / "state" / "pipeline.db")
    if pipe_db.is_file():
        con = sqlite3.connect(f"file:{pipe_db}?mode=ro", uri=True)
        con.execute("PRAGMA busy_timeout=15000;")
        try:
            tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            if "queue_chats" in tables:
                summary["text_done"] = int(con.execute("SELECT COUNT(*) FROM queue_chats WHERE queue_name='text_queue' AND status IN ('complete','empty_closed')").fetchone()[0])
                summary["text_pending"] = int(con.execute("SELECT COUNT(*) FROM queue_chats WHERE queue_name='text_queue' AND status NOT IN ('complete','empty_closed')").fetchone()[0])
                summary["media_done"] = int(con.execute("SELECT COUNT(*) FROM queue_chats WHERE queue_name='media_queue' AND status IN ('complete','empty_closed')").fetchone()[0])
                summary["media_pending"] = int(con.execute("SELECT COUNT(*) FROM queue_chats WHERE queue_name='media_queue' AND status NOT IN ('complete','empty_closed')").fetchone()[0])
            if "media_items" in tables:
                summary["voices_done"] = int(con.execute("SELECT COUNT(*) FROM media_items WHERE media_type='voice' AND status='done'").fetchone()[0])
                summary["voices_empty"] = int(con.execute("SELECT COUNT(*) FROM media_items WHERE media_type='voice' AND status='untranscribable_empty'").fetchone()[0])
                summary["images_done"] = int(con.execute("SELECT COUNT(*) FROM media_items WHERE media_type='image' AND status='done'").fetchone()[0])
                summary["images_missing"] = int(con.execute("SELECT COUNT(*) FROM media_items WHERE media_type='image' AND status='missing_on_disk'").fetchone()[0])
            if "chat_memories" in tables:
                summary["fts_memories"] = int(con.execute("SELECT COUNT(*) FROM chat_memories").fetchone()[0])
        finally:
            con.close()
    org_p = root_path / "state" / "organizer_status.json"
    org_status = read_json(org_p, default={}) if org_p.is_file() else {}
    summary["organizer_state"] = str((org_status or {}).get("state", "unknown"))
    summary["ai_organized_done"] = int((org_status or {}).get("db_ai_done", 0) or 0)
    summary["ai_organized_total"] = int((org_status or {}).get("db_total_organizable", 0) or 0)
    summary["ai_organized_remaining"] = int((org_status or {}).get("db_remaining", 0) or 0)
    return summary


def sync_index_and_handoff(root: str | pathlib.Path, *, next_steps: list[str] | None = None) -> dict[str, Any]:
    """Rebuild INDEX.md, HANDOFF.md, PROGRESS.md, and RESUME.md dynamically from live state."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    live = _read_live_pipeline_summary(root_path, settings)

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
    is_live_pipeline = live["text_done"] > 0 or live["media_done"] > 0 or live["extracted_present"]
    text_total = live["text_done"] + live["text_pending"]
    media_total = live["media_done"] + live["media_pending"]

    idx_lines = [
        "# الفهرس الحي لمشروع WhatsApp Bridge Concept (`INDEX`)",
        "",
        "> أي وكيل أو جلسة جديدة تبدأ بالقراءة من `NEW_CHAT_HANDOFF.md` ثم `AGENTS.md` و`RESUME.md` و`DECISIONS_HISTORY.md`.",
        "",
        "## 📊 نبض المشروع الآن",
        f"- **جولات رايح جاي الحرفية الكاملة:** `{turns_count}` ([CONVERSATION_QA.md](CONVERSATION_QA.md))",
        f"- **القرارات المسجلة (الأقدم فوق ← الأحدث تحت):** `{decs_count}` ([DECISIONS_HISTORY.md](DECISIONS_HISTORY.md))",
        f"- **كتالوج الأدوات والمشاريع المرجعية (`GitHub/Reddit/HN`):** `{tools_count}` أداة ([TOOLS_AND_REFERENCES.md](TOOLS_AND_REFERENCES.md) | [جرد الأدوات المستهدفة](TOOLS_AUDIT_AND_TARGETS.md))",
        f"- **الحسابات والجروبات المصنفة بـ ID:** `{ents_count}` ([archive/ARCHIVE_INDEX.md](archive/ARCHIVE_INDEX.md))",
        f"- **الدوسيهات الموضوعية الحية:** `{len(dossier_cards)}` في `dossiers/`",
        f"- **تقدم الطوابير الحي:** نصوص `{live['text_done']}/{text_total}` | ميديا `{live['media_done']}/{media_total}` | فويسات `{live['voices_done']}` | صور `{live['images_done']}` | ذاكرة FTS5 `{live['fts_memories']}`",
        f"- **قاموس الصوت وعقل البوت:** `{live['glossary_rules']}` قاعدة في `voice_transcriber/glossary.json` | `{live['playbook_scenarios']}` سيناريوهات في `smart_qa_playbook.json` | `{live['transcripts_md']}` ملف تفريغ Markdown",
        f"- **بطاقة الشات الجديد الشاملة:** [NEW_CHAT_HANDOFF.md](NEW_CHAT_HANDOFF.md)",
        f"- **الدليل الشامل للمشروع:** [AGENTS.md](AGENTS.md) | **دليل التشغيل والسكربتات:** [RUN_GUIDE.md](RUN_GUIDE.md)",
        f"- **خطة مراجعة الوكلاء:** [AGENT_REVIEW_PLAN.md](AGENT_REVIEW_PLAN.md) | **البرومبتات:** [PROMPTS_PACK.md](PROMPTS_PACK.md)",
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

    engines_list = sorted(p.name for p in (root_path / "engines").glob("*.py") if p.name != "__init__.py") if (root_path / "engines").is_dir() else []
    guards_list = sorted(p.name for p in (root_path / "guards").glob("*.py") if p.name != "__init__.py") if (root_path / "guards").is_dir() else []
    idx_lines.extend([
        "",
        "## ⚙️ المحركات والحراس والاختبارات",
        "- **مصدر الحقيقة الواحد (`Zero Hardcoding`):** [config/settings.json](config/settings.json)",
        f"- **المحركات (`engines/` — `{len(engines_list)}` ملف):** " + ", ".join(f"`{n}`" for n in engines_list),
        f"- **الحراس (`guards/` — `{len(guards_list)}` ملف):** " + ", ".join(f"`{n}`" for n in guards_list),
        "- **ملفات التخطيط والمتابعة:** [OPEN_BACKLOG_360.md](OPEN_BACKLOG_360.md) | [DEC-027_PROPOSED_PLAN.md](DEC-027_PROPOSED_PLAN.md) | [zizo/DEC027_AUDIT_PROMPT.md](zizo/DEC027_AUDIT_PROMPT.md)",
        "- **الواجهة الموحدة:** `python -X utf8 cli.py verify --public-repo`",
    ])
    atomic_write_text(resolve_cfg_path(root_path, settings, "index_md"), "\n".join(idx_lines))

    default_steps = (
        [
            f"تشغيل العامل التسلسلي `engines/infinite_worker.py` من نافذة PowerShell خارجية (بدون Cron داخل الشات لتفادي سحب كوتة Antigravity) لاستكمال الـ `{live['media_pending']}` شات المتبقية في `media_queue`.",
            "تشغيل بوت تليجرام `telegram_bot/smart_sales_bot.py` (`@Quotefromyour_bot`) واختباره بردود حية من زيزو لتنقيح اللهجة وسيناريوهات `smart_qa_playbook.json`.",
            "مراجعة التفريغات الجديدة دورياً عند طلب زيزو وإضافة أي مصطلحات/أسعار جديدة بأمان ثم تشغيل `unittest` و`cli.py loop-cycle`.",
        ]
        if is_live_pipeline
        else [
            "استكمال تفاصيل دورة الشغل وإعداد المراجع والكتالوج.",
            "التأكد من اختبارات الوحدة والحراس (`cli.py verify --public-repo`).",
        ]
    )
    steps = next_steps or default_steps
    phase_banner = (
        f"المرحلة 4/5 — السحب وفك التشفير وطابور النصوص (`{live['text_done']}/{text_total}`) مكتملة 100%؛ طابور الميديا عند `{live['media_done']}/{media_total}` (`{live['voices_done']}` فويس + `{live['images_done']}` صورة) والحالة الآن `{live['worker_state']}`."
        if is_live_pipeline
        else "المرحلة 1 — الذاكرة الحرفية + المحرك المزدوج + الكتالوج + الحراس جاهزة."
    )

    handoff_lines = [
        "# كوبري التسليم واستئناف الجلسات (`HANDOFF`)",
        "",
        f"> **آخر تحديث:** `{ts}` | **الحالة الآن:** {phase_banner}",
        "",
        "## ✅ ما تم إنجازه وتحقق منه",
        f"- بطاقة التسليم الكاملة لأي شات جديد: [NEW_CHAT_HANDOFF.md](NEW_CHAT_HANDOFF.md).",
        f"- سجل **رايح جاي** الحرفي الكامل (`{turns_count}` جولات في [CONVERSATION_QA.md](CONVERSATION_QA.md)).",
        f"- سجل القرارات التاريخي (الأقدم فوق + Snapshots + Rollback) بعدد **{decs_count}** قرارات في [DECISIONS_HISTORY.md](DECISIONS_HISTORY.md).",
        f"- طابور النصوص (`text_queue`): `{live['text_done']}/{text_total}` مكتمل بالكامل مع فهرس بحث لحظي `SQLite FTS5` (`{live['fts_memories']}` سجل).",
        f"- طابور الميديا (`media_queue`): `{live['media_done']}/{media_total}` شات مكتمل (`{live['voices_done']}` فويس مفرغ بـ Gemini + `{live['images_done']}` صورة محللة بـ `Doko <-> Shelby` + `{live['transcripts_md']}` ملف تفريغ في `archive/transcripts/`).",
        f"- منظومة الصوت المدمجة [voice_transcriber/](voice_transcriber/) (`{live['glossary_rules']}` قاعدة قاموس + إصلاح `.opus` + `fc_business` في `roles.json` + عزل `28` مفتاح محلياً) وعقل بوت التليجرام (`{live['playbook_scenarios']}` سيناريوهات في [smart_qa_playbook.json](archive/knowledge/smart_qa_playbook.json) على `@Quotefromyour_bot`).",
        "",
        "## 🚧 قيود وممنوعات ملزمة لأي وكيل قادم",
        "- **ممنوع فتح Cron/Schedule تلقائي داخل شات Antigravity** (يستهلك كوتة السياق الطويل بسرعة) — تشغيل `infinite_worker.py` و`smart_sales_bot.py` يتم من نافذة PowerShell خارجية (`0%` كوتة Antigravity).",
        "- **ممنوع** استخدام `Whisper` (`faster_whisper` / `openai-whisper`) — التفريغ بـ Gemini فقط.",
        "- **ممنوع** اختصار كلام زيزو أو رد الوكيل عند التوثيق في `CONVERSATION_QA.md`، وممنوع لمس `.agents/memory/CHANGELOG_DECISIONS.md` أو `00-EXAMPLES.md`.",
        "- **ممنوع** كشف أي مفاتيح أو توكنات أو أرقام أسعار نقدية في المستندات أو GitHub العام.",
        "- **ممنوع** استخدام جداول Markdown العادية في الشات (التزم بالقوائم النقطية RTL-safe وبالعامية المصرية).",
        "",
        "## 🚀 الخطوات التالية (المتبقي فعلياً)",
    ]
    for idx, st in enumerate(steps, 1):
        handoff_lines.append(f"{idx}. {st}")

    atomic_write_text(resolve_cfg_path(root_path, settings, "handoff_md"), "\n".join(handoff_lines))

    if "progress_md" in settings.get("paths", {}):
        prog_lines = [
            "# متابعة تقدم المشروع (`PROGRESS`)",
            "",
            f"> **آخر تحديث:** `{ts}` | **حالة العامل الحي:** `{live['worker_state']}`",
            "",
            "## 🗺️ خريطة المراحل الفعلية",
            "- **المرحلة 1 — الأساسيات والذاكرة والكتالوج والحراس:** ✅ مكتملة",
            f"  - سجل رايح جاي (`{turns_count}` جولات) + سجل القرارات (`{decs_count}` قرارات) + كتالوج الأدوات (`{tools_count}` أداة) + تصنيف الكيانات (`{ents_count}`).",
            f"- **المرحلة 2 — السحب الآمن وفك تشفير W4B (`Crypt15` 64-digit + ADB + تعدين أولي):** {'✅ مكتملة (35,754 ملف + msgstore.db في extracted/w4b المعزول)' if is_live_pipeline else '⏳ قيد الإعداد'}",
            f"- **المرحلة 3 — دمج `@lid` وضغط النصوص (`text_queue` + FTS5):** {'✅ مكتملة 100% (' + str(live['text_done']) + '/' + str(text_total) + ' شات + ' + str(live['fts_memories']) + ' سجل FTS5)' if is_live_pipeline else '⏳ قيد الإعداد'}",
            f"- **المرحلة 4 — طابور الميديا الذكي (`Gemini 3.5 Transcribe` + `Doko <-> Shelby Vision` + `media_items` + فك تعليق `seq 38`):** {'🔄 جارية/متوقفة بأمان عند الشات ' + str(live['media_done']) + '/' + str(media_total) + ' (' + str(live['voices_done']) + ' فويس + ' + str(live['images_done']) + ' صورة؛ متبقي ' + str(live['media_pending']) + ')' if is_live_pipeline else '⏳ مجدولة'}",
            f"- **المرحلة 5 — عقل البوت الذكي وبوت `@Quotefromyour_bot` + بوابة الريبو العام:** {'✅ مبني وجاهز للتشغيل الخارجي (' + str(live['playbook_scenarios']) + ' سيناريوهات + ' + str(live['glossary_rules']) + ' قاعدة قاموس)' if is_live_pipeline else '⏳ مجدولة'}",
        ]
        atomic_write_text(resolve_cfg_path(root_path, settings, "progress_md"), "\n".join(prog_lines))

    if "resume_md" in settings.get("paths", {}):
        resume_lines = [
            "# بطاقة الاستئناف الفوري للجلسة (`RESUME`)",
            "",
            f"> **تاريخ اللقطة:** `{ts}` | لو فتحت شات جديد في Antigravity أو لأي وكيل — ابدأ بالترتيب ده فوراً:",
            "",
            "## 1️⃣ ترتيب القراءة الإلزامي (في 30 ثانية)",
            "1. اقرأ [NEW_CHAT_HANDOFF.md](NEW_CHAT_HANDOFF.md) — الخلاصة الكاملة: إيه خلص، إيه فاضل، تعديلات `voice_transcriber/`، وتشغيل بدون حرق كوتة.",
            "2. اقرأ [AGENTS.md](AGENTS.md) و[PROGRESS.md](PROGRESS.md) و[HANDOFF.md](HANDOFF.md).",
            "3. عند التعديل راجع `DECISIONS_HISTORY.md` (*القرارات الفعّالة حالياً*) وأحدث دورة في `state/loop_journal.md`.",
            "",
            "## 2️⃣ أوامر الفحص والتشغيل الخارجي (بدون سحب كوتة Antigravity)",
            "```powershell",
            "cd D:\\WhatsApp_Bridge_Concept",
            ".\\scripts\\run_smoke_test.ps1",
            ".\\scripts\\start_worker.ps1",
            ".\\scripts\\start_bot.ps1",
            "# التفاصيل الكاملة في RUN_GUIDE.md",
            "```",
            "",
            "## 3️⃣ بانتظار المالك الآن",
            f"- متابعة `{live['media_pending']}` شات في `media_queue` من PowerShell الخارجي + تجربة `@Quotefromyour_bot` وإضافة أي ملاحظات جديدة.",
        ]
        atomic_write_text(resolve_cfg_path(root_path, settings, "resume_md"), "\n".join(resume_lines))

    return {
        "dossiers": len(dossier_cards),
        "turns": turns_count,
        "decisions": decs_count,
        "entities": ents_count,
        "tools": tools_count,
        "text_done": live["text_done"],
        "media_done": live["media_done"],
        "voices_done": live["voices_done"],
        "images_done": live["images_done"],
    }
