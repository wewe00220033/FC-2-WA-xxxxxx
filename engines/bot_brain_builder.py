# -*- coding: utf-8 -*-
"""Bot Brain Builder: distills transcripts, chats, and media into smart Telegram sales playbook & persona."""

from __future__ import annotations

from collections import Counter
import json
import pathlib
import re
import sqlite3
from typing import Any

from engines.domain_registry import get_order_flow_spec
from engines.entity_memory import consolidate_entity_memories, list_active_skills_index
from engines.menu_catalog import (
    DEFAULT_AMOUNT_RANGE,
    DEFAULT_DEAL_STAGES,
    DEFAULT_ONBOARDING_QUESTIONS,
    DEFAULT_PAYMENT_CHANNELS,
)
from engines.store import atomic_write_json, load_settings, now_iso, read_json, resolve_cfg_path
from guards.persona_guard import persona_config
from guards.public_repo_sanitizer import active_public_rules, sanitize_public_text

BASE_SCENARIOS: list[dict[str, Any]] = [
    {
        "intent": "sell_coins",
        "title": "بيع كوينز لينا (العميل بيبيع)",
        "keywords": ["ابيع", "هبيع", "هبيعلك", "بيع", "عندى كوينز", "عندي كوينز", "معايا كوينز", "تشتري", "بتاخدوا", "ابيعهم", "هبيعهم", "عاوز ابيع", "عايز ابيع"],
        "strong_keywords": ["ابيع", "هبيع", "هبيعلك", "هبيعهم", "عاوز ابيع", "عايز ابيع", "معايا كوينز", "عندي كوينز", "عندى كوينز", "تشتري", "بتاخدوا"],
        "required_slots": ["platform", "market_open", "amount", "transfer_type", "payment_method"],
        "smart_reply_ar": (
            "أهلاً بيك يا فندم! منورنا 🤝 بنشتري كوينز FC على PS4/PS5 وXbox وPC.\n"
            "عشان أقولك أنسب سعر وخطوة التنفيذ حالاً، ابعتلي:\n"
            "🔹 المنصة: (`PS` / `Xbox` / `PC`)\n"
            f"🔹 الكمية المتاحة عندك: (من `{DEFAULT_AMOUNT_RANGE['min_label']}` لحد `{DEFAULT_AMOUNT_RANGE['max_label']}`)\n"
            "🔹 نوع التحويل المناسب: عادي (`24` ساعة) ولا فوري (`ساعة واحدة`)\n"
            f"🔹 وسيلة الاستلام: ({' / '.join(DEFAULT_PAYMENT_CHANNELS)})"
        ),
    },
    {
        "intent": "buy_coins",
        "title": "شراء كوينز مننا (العميل بيشتري)",
        "keywords": ["اشتري", "هشتري", "اشحن", "هشحن", "شراء", "عايز كوينز", "عاوز كوينز", "محتاج كوينز", "عاوز اشتري", "عايز اشتري", "كوينز", "عاوز كوين"],
        "strong_keywords": ["اشتري", "أشتري", "هشتري", "اشحن", "هشحن", "عايز اشتري", "عاوز اشتري", "عايز كوينز", "عاوز كوينز", "محتاج كوينز", "شراء كوينز"],
        "required_slots": ["platform", "market_open", "amount", "transfer_type", "payment_method"],
        "smart_reply_ar": (
            "أهلاً بيك يا فندم! 🎮 الكوينز متوفرة بأمان تام على `PS4/PS5` و`Xbox` و`PC`.\n"
            "حددلي بس:\n"
            "🔹 المنصة بتاعتك إيه؟\n"
            "🔹 محتاج كام كوينز تقريباً؟\n"
            f"🔹 تحب التسليم فوري ولا عادي؟ وبتفضل الدفع إزاي (`InstaPay` / محافظ / `Telda` / `Binance USDT`)؟"
        ),
    },
    {
        "intent": "transfer_speed",
        "title": "الفرق بين التحويل العادي والفوري",
        "keywords": ["فوري", "عادي", "24", "ساعه", "ساعة", "وقت", "امتي", "امتى", "مده", "مدة"],
        "required_slots": ["platform"],
        "smart_reply_ar": (
            "ببساطة شديدة، عندنا نظامين شغل مضمونين 100%:\n"
            "🔹 **التحويل الفوري:** بيخلص تقريباً في خلال ساعة واحدة (ممتاز لو مستعجل).\n"
            "🔹 **التحويل العادي:** بياخد حتى `24` ساعة بهدوء وبسعر أعلى للمورد/توفير أكبر.\n"
            "قولي منصتك وكميتك ونظبطلك الأحسن ليك حالاً!"
        ),
    },
    {
        "intent": "payment_methods",
        "title": "وسائل الدفع والاستلام المعتمدة",
        "keywords": ["انستاباي", "instapay", "فودافون", "اتصالات", "اورنج", "تيلدا", "telda", "usdt", "بنك", "محفظه", "محفظة", "دفع", "حساب", "تحويل"],
        "required_slots": [],
        "smart_reply_ar": (
            "متاح معانا كل طرق الدفع والاستلام السريعة داخل وخارج مصر:\n"
            "🔹 `InstaPay` (فوري)\n"
            "🔹 `Vodafone Cash` / `Etisalat Cash` / `Orange Cash` / `WE Pay`\n"
            "🔹 `Telda` وتحويل بنكي مباشر\n"
            "🔹 `Binance USDT` (Crypto)\n"
            "لو جاهز بالكمية والمنصة ابعتلي ونكمل فوراً، ولو معاك صورة إيصال ابعتها هنا وهفحصها لك."
        ),
    },
    {
        "intent": "accounts_sharing",
        "title": "حسابات وتضمين (Full / Primary / Secondary / PS Plus / Backup Codes)",
        "keywords": ["فول", "برايمري", "سكندري", "primary", "secondary", "full", "اكونت", "اكونتات", "تضمين", "حساب", "حسابات", "اشتراك", "ستور", "امبريال", "بلس", "backup", "كود", "تجاري", "بري اوردر", "pre order"],
        "strong_keywords": ["برايمري", "سكندري", "فول", "اكونت", "اكونتات", "تضمين", "اشتراك", "بلس", "حسابات"],
        "required_slots": ["platform", "account_tier"],
        "smart_reply_ar": (
            "موجودين يا فندم في شغل الحسابات والتضمين (`Full Account` / `Primary Share` / `Secondary Share` / `PlayStation Plus`) لـ `PS5` / `PS4` / `Xbox`:\n"
            "🔹 قولّي تقصد أي لعبة وإصدار وأي جهاز؟\n"
            "🔹 وهل عايز `Primary` ولا `Secondary` ولا `Full Account` بالإيميل الأساسي؟ (ولو للتسليم أو التفعيل بتجهّز الـ `Backup Codes` وقت التنفيذ)."
        ),
    },
    {
        "intent": "snipe_wholesale",
        "title": "سنايب وتجارة الجملة والويب أب",
        "keywords": ["سنايب", "snipe", "استوك", "تجار", "تاجر", "مورد", "جمله", "جملة", "ويب اب", "web app"],
        "required_slots": ["platform"],
        "smart_reply_ar": (
            "أهلاً بكل إخواتنا التجار والموردين! 📈\n"
            "بنتعامل يومياً في كميات الجملة والـ `Snipe` وشغل الـ `Web App` على `Xbox` و`PC` و`PS`.\n"
            "ابعتلي الاستوك المتاح عندك يومياً والمنصة وطريقة الحساب (`InstaPay` / `Binance USDT`) عشان نربط شغل مستمر مع بعض."
        ),
    },
    {
        "intent": "safety_assurance",
        "title": "الأمان وضمان الحساب وضريبة EA 5%",
        "keywords": ["امان", "أمان", "بان", "حظر", "تصفير", "ضمان", "مضمون", "امنه", "ضريبه", "ضريبة", "ترانسفير ماركت", "transfer market", "ممنوع"],
        "required_slots": [],
        "smart_reply_ar": (
            "أهم حاجة عندنا أمان أكونتك قبل أي خطوة 🛡️\n"
            "التحويلات بتتم بطرق مدروسة (`Comfort Trade` / `Web App` / `Coins Sender`) بتوزيع مريح ومختبر، مع مراعاة ضريبة سوق `EA 5%` عشان يوصلك صافي الكمية المتفق عليها.\n"
            "بس أهم حاجة تمشي على التعليمات البسيطة اللي هنبعتهالك وقت التنفيذ بالحرف."
        ),
    },
    {
        "intent": "digital_cards_store",
        "title": "بطاقات الشحن وكروت الستور (Razer Gold / PSN / Xbox / Google Play)",
        "keywords": ["razer", "ريزر", "ستور", "كارت", "كروت", "psn", "itunes", "ايتونز", "gift", "جيفت", "بطاقه", "بطاقة", "mtcgame", "google play", "جوجل بلاي"],
        "required_slots": ["payment_method"],
        "smart_reply_ar": (
            "بنشتغل كمان في بطاقات الستور والـ `Gift Cards` (`Razer Gold` / `PSN` / `Xbox` / `Google Play` / `iTunes`) بسعر الدولار والسوق الحي 💳\n"
            "ابعتلي نوع البطاقة والفئة والريجون (`US / UAE / Global`) وكمية الـ `Stock` المتاحة عندك وهرد عليك بأفضل تقييم حالاً."
        ),
    },
    {
        "intent": "fut_boosting_challenges",
        "title": "لعب ماتشات FUT Champions والتحديات (Rank 1 / Division Rivals / Squad Battles / Season Leveling / SBC)",
        "keywords": ["فوت تشامبيونز", "ماتشات", "ماتش", "تحدي", "sbc", "rivals", "رايفلز", "رافلز", "بوستنج", "رانك", "rank", "wins", "ديفيجن", "ليفلات", "سيزون", "سكواد باتل", "squad battles", "تصفيات"],
        "required_slots": ["platform"],
        "smart_reply_ar": (
            "متاح معانا كمان شغل `FUT Champions` (`Rank 1` / `Champions Finals`) وتقفيل `Division Rivals` و`Squad Battles` والمهمات (`SBC` / `Season Leveling`) بأعلى مستوى 🎮🔥\n"
            "قولي منصتك (`PS4` / `PS5` / `Xbox` / `PC`) والرانك أو التحدي المطلوب وهبلغك بالتفاصيل والمواعيد فوراً!"
        ),
    },
    {
        "intent": "account_security_recovery",
        "title": "تأمين الحسابات وتغيير بيانات الـ Gmail / Outlook / Recovery",
        "keywords": ["تامين", "تأمين", "ريكفر", "recovery", "outlook", "gmail", "تو ستيبس", "check activity", "باسورد", "موبايل تاني", "اجهزه", "أجهزة", "sign out"],
        "required_slots": [],
        "smart_reply_ar": (
            "لتأمين أي حساب `Gmail` أو `Outlook` بعد الاستلام بدون مشاكل 🔐:\n"
            "🔹 شيل الموبايلات والجلسات القديمة الأول **قبل** تغيير الباسورد.\n"
            "🔹 عدّل الـ `Recovery Email` والـ `Recovery Phone` وفعل `2-Step Verification`.\n"
            "🔹 لو ظهر تنبيه `Check Activity` أكد بـ `Yes` واعمل `Sign Out` وادخل من جديد.\n"
            "🔹 ولو جالك تعليق على الجهاز استخدم `Manage accounts on this device` -> `Remove Account`."
        ),
    },
]


def _normalize_ar(text: str) -> str:
    t = re.sub(r"[\u064b-\u065f\u0670\u0640]", "", (text or "").strip().lower())
    return t.translate(str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ة": "ه", "ى": "ي"}))


def rebuild_bot_brain(root: str | pathlib.Path) -> dict[str, Any]:
    """Mine compacted chat memories + live voice/vision outputs + owner replies into bot playbook & persona."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    pipe_db = resolve_cfg_path(root_path, settings, "pipeline_db")
    knowledge_cfg = settings.get("knowledge_mining", {})
    playbook_path = root_path / knowledge_cfg.get("smart_playbook_file", "archive/knowledge/smart_qa_playbook.json")
    persona_path = root_path / knowledge_cfg.get("persona_style_file", "archive/knowledge/zizo_persona_style.json")
    vision_pat_path = root_path / knowledge_cfg.get("vision_patterns_file", "archive/knowledge/vision_patterns.json")
    insights_path = resolve_cfg_path(root_path, settings, "knowledge_dir") / "loop_insights.json"

    faq_data = read_json(root_path / knowledge_cfg.get("faq_file", "archive/knowledge/faq_patterns.json"), default={})
    owner_audit = read_json(root_path / knowledge_cfg.get("owner_reply_audit_file", "archive/knowledge/owner_reply_audit.json"), default={})

    topic_counts: dict[str, int] = {}
    voices_done = 0
    images_done = 0
    text_chats_done = 0
    media_chats_done = 0
    sample_voice_insights: list[str] = []
    owner_voice_insights: list[str] = []
    sample_vision_insights: list[str] = []
    sample_chat_cues: list[str] = []
    mined_from_me_phrases: list[str] = []
    ai_organized_count = 0
    ai_faq_cues: list[str] = []
    ai_faq_seen: set[str] = set()
    ai_reply_audits: list[str] = []
    msg_db = resolve_cfg_path(root_path, settings, "extracted_dir") / "w4b" / "decrypted" / "msgstore.db"

    pub_rules = active_public_rules(root_path)

    def _clean_pub_str(val: Any) -> str:
        if not val:
            return ""
        cleaned, _ = sanitize_public_text(str(val), rules=pub_rules)
        return cleaned

    def _canonical_faq_key(text: str) -> str:
        """Collapse near-duplicate FAQ cues (diacritics, question marks, filler 'كوينز') into one dedup key."""
        t = re.sub(r"[\u064b-\u065f\u0670\u0640]", "", str(text or "").strip().lower())
        t = t.translate(str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ة": "ه", "ى": "ي"}))
        t = re.sub(r"[?؟!.,،:؛\"'`]+", " ", t)
        t = re.sub(r"(?<![\w\u0621-\u064a])(?:ال)?(?:كوينز|كوينس|coins)(?![\w\u0621-\u064a])", " ", t)
        return re.sub(r"\s+", " ", t).strip()

    def _normalize_coins_term(text: str) -> str:
        """Unify a bare 'Coins' mention into the approved 'EA FC Coins' wording."""
        return re.sub(r"(?<!EA FC )(?<!FC )\bCoins\b", "EA FC Coins", str(text or ""))

    def _sanitize_nested(obj: Any) -> Any:
        if isinstance(obj, str):
            return _clean_pub_str(obj)
        if isinstance(obj, list):
            return [_sanitize_nested(item) for item in obj]
        if isinstance(obj, dict):
            return {k: _sanitize_nested(v) for k, v in obj.items()}
        return obj

    voice_candidates: list[tuple[int, str, str]] = []
    if pipe_db.is_file():
        con = sqlite3.connect(f"file:{pipe_db}?mode=ro", uri=True)
        con.execute("PRAGMA busy_timeout=15000;")
        try:
            for t, c in con.execute("SELECT primary_topic, COUNT(*) FROM chat_memories GROUP BY primary_topic").fetchall():
                if t:
                    topic_counts[str(t)] = int(c)
            text_chats_done = int(con.execute("SELECT COUNT(*) FROM queue_chats WHERE queue_name='text_queue' AND status='complete'").fetchone()[0])
            media_chats_done = int(con.execute("SELECT COUNT(*) FROM queue_chats WHERE queue_name='media_queue' AND status='complete'").fetchone()[0])

            for mid, rel_p, txt in con.execute(
                "SELECT msg_id, rel_path, polished_text FROM media_items "
                "WHERE media_type='voice' AND status='done' AND polished_text != '' ORDER BY updated_at DESC LIMIT 300"
            ).fetchall():
                clean_raw = str(txt).strip().replace("\n", " ")[:220]
                clean = _clean_pub_str(clean_raw)
                norm_rel = str(rel_p or "").replace("\\", "/")
                if clean:
                    voice_candidates.append((int(mid), norm_rel, clean))
                    if len(sample_voice_insights) < 12:
                        sample_voice_insights.append(clean)

            for (txt_img,) in con.execute(
                "SELECT polished_text FROM media_items "
                "WHERE media_type='image' AND status='done' AND polished_text != '' ORDER BY updated_at DESC LIMIT 40"
            ).fetchall():
                low_img = str(txt_img).lower()
                if any(bad in low_img for bad in ("مش قادر أعرض محتوى الصورة", "ارفع الصورة نفسها", "cannot view the image", "unable to access")):
                    continue
                clean_img = _clean_pub_str(str(txt_img).strip().replace("\n", " ")[:220])
                if clean_img and len(sample_vision_insights) < 12:
                    sample_vision_insights.append(clean_img)

            voices_done = int(con.execute("SELECT COUNT(*) FROM media_items WHERE media_type='voice' AND status='done'").fetchone()[0])
            images_done = int(con.execute("SELECT COUNT(*) FROM media_items WHERE media_type='image' AND status='done'").fetchone()[0])

            away_noise_markers = ("توقف الشغل", "توقف النشاط", "النشاط متوقف", "ظروف شخصية", "ظروف خاصه", "الشغل متوقف مؤقت")
            for s_txt in con.execute(
                "SELECT summary_text FROM chat_memories WHERE primary_topic IN ('coins_fc','accounts_sharing','snipe_trade') AND compacted_count >= 4 ORDER BY compacted_count DESC, updated_at DESC LIMIT 60"
            ).fetchall():
                raw_block = str(s_txt[0] or "")
                if any(mk in raw_block for mk in away_noise_markers):
                    continue
                raw_lines = [
                    re.sub(r"https?://\S+", "[REDACTED_LINK]", ln).strip()
                    for ln in raw_block.splitlines()[0:3]
                    if ln.strip() and "http" not in ln.lower() and not ln.strip().startswith("#")
                ]
                joined = _clean_pub_str(" / ".join(raw_lines[:2]).strip()[:200])
                if joined and len(sample_chat_cues) < 10:
                    sample_chat_cues.append(joined)

            mem_cols = {r[1] for r in con.execute("PRAGMA table_info(chat_memories)").fetchall()}
            if "ai_organized_json" in mem_cols:
                ai_organized_count = int(
                    con.execute(
                        "SELECT COUNT(*) FROM chat_memories WHERE json_valid(ai_organized_json) AND COALESCE(json_extract(ai_organized_json, '$.status'), '') = 'done'"
                    ).fetchone()[0]
                )
                ai_rows = con.execute(
                    "SELECT ai_organized_json FROM chat_memories "
                    "WHERE json_valid(ai_organized_json) AND COALESCE(json_extract(ai_organized_json, '$.status'), '') = 'done' "
                    "AND compacted_count >= 4 "
                    "ORDER BY CASE WHEN primary_topic IN ('coins_fc','accounts_sharing','snipe_trade') THEN 0 ELSE 1 END ASC, compacted_count DESC, updated_at DESC LIMIT 300"
                ).fetchall()
                for (raw_ai,) in ai_rows:
                    try:
                        parsed_ai = json.loads(raw_ai)
                    except Exception:
                        continue
                    if not isinstance(parsed_ai, dict):
                        continue
                    org_inner = parsed_ai.get("organized") or {}
                    sum_ar = str(org_inner.get("summary_ar") or "")
                    ra_raw = str(org_inner.get("reply_audit") or "").strip()
                    is_away_chat = any(mk in sum_ar or mk in ra_raw for mk in away_noise_markers)
                    for fq in org_inner.get("faq_cues") or []:
                        fq_s = _normalize_coins_term(_clean_pub_str(str(fq).strip()[:180]))
                        fq_key = _canonical_faq_key(fq_s)
                        if fq_s and fq_key and fq_key not in ai_faq_seen and len(ai_faq_cues) < 50:
                            ai_faq_seen.add(fq_key)
                            ai_faq_cues.append(fq_s)
                    if is_away_chat:
                        continue
                    ra = _clean_pub_str(ra_raw[:200])
                    if ra and ra not in ai_reply_audits and len(ai_reply_audits) < 12:
                        ai_reply_audits.append(ra)
        finally:
            con.close()

    if msg_db.is_file():
        con_msg = sqlite3.connect(f"file:{msg_db}?mode=ro", uri=True)
        try:
            phrase_ctr: Counter[str] = Counter()
            for (txt_me,) in con_msg.execute(
                "SELECT text_data FROM message WHERE from_me=1 AND text_data IS NOT NULL "
                "AND length(text_data) BETWEEN 3 AND 110 ORDER BY _id DESC LIMIT 40000"
            ).fetchall():
                t = " ".join(str(txt_me).split())
                tl = t.lower()
                if not t or "http" in tl or "ipn.eg" in tl or "instapay" in tl or "@" in t:
                    continue
                if re.search(r"(?:\+?\d[\d\-\s]{7,}|password|pass\b)", tl):
                    continue
                clean_t = _clean_pub_str(t)
                if clean_t and "[REDACTED" not in clean_t:
                    phrase_ctr[clean_t] += 1
            mined_from_me_phrases = [p for p, _ in phrase_ctr.most_common(12)]

            if voice_candidates:
                mids = [mid for mid, _, _ in voice_candidates]
                placeholders = ",".join("?" for _ in mids)
                from_me_ids = {
                    int(r[0])
                    for r in con_msg.execute(
                        f"SELECT _id FROM message WHERE _id IN ({placeholders}) AND from_me = 1",
                        mids,
                    ).fetchall()
                }
                from guards.persona_guard import evaluate_reply_persona

                for mid, _rel, clean_txt in voice_candidates:
                    if mid in from_me_ids and len(owner_voice_insights) < 10:
                        if evaluate_reply_persona(clean_txt, settings=settings)["compliant"]:
                            owner_voice_insights.append(clean_txt)
        finally:
            con_msg.close()

    order_spec = get_order_flow_spec(settings)
    # Merge scenario frequencies dynamically from live FTS summaries & FAQs
    playbook_scenarios: list[dict[str, Any]] = []
    for sc in BASE_SCENARIOS:
        sc_copy = dict(sc)
        if sc["intent"] in {"sell_coins", "buy_coins"}:
            sc_copy["required_slots"] = [s for s in order_spec["required_slots"] if s != "direction"]
        if sc["intent"] == "sell_coins":
            sc_copy["smart_reply_ar"] = (
                "أهلاً بيك يا فندم! منورنا 🤝 بنشتري كوينز FC على PS4/PS5 وXbox وPC.\n"
                "عشان أقولك أنسب سعر وخطوة التنفيذ حالاً، ابعتلي:\n"
                "🔹 المنصة: (`PS` / `Xbox` / `PC`)\n"
                f"🔹 الكمية المتاحة عندك: (من `{order_spec['amount_range']['min_label']}` لحد `{order_spec['amount_range']['max_label']}`)\n"
                "🔹 نوع التحويل المناسب: عادي (`24` ساعة) ولا فوري (`ساعة واحدة`)\n"
                f"🔹 وسيلة الاستلام: ({' / '.join(order_spec['payment_channels'])})"
            )
            if sample_voice_insights:
                sc_copy["live_voice_examples_count"] = len(sample_voice_insights)
        playbook_scenarios.append(sc_copy)

    playbook = {
        "schema_version": "1.0",
        "updated_at": now_iso(),
        "order_flow_fingerprint": order_spec["config_fingerprint"],
        "coverage": {
            "text_chats_compacted": text_chats_done,
            "media_chats_completed": media_chats_done,
            "ai_organized_chats": ai_organized_count,
            "voices_transcribed": voices_done,
            "images_analyzed": images_done,
            "topics_distribution": topic_counts,
        },
        "faq_top_patterns": _sanitize_nested(faq_data.get("patterns", [])),
        "ai_discovered_faq_cues": _sanitize_nested(ai_faq_cues),
        "ai_reply_audits": _sanitize_nested(ai_reply_audits),
        "scenarios": playbook_scenarios,
        "onboarding_questions": list(order_spec["onboarding_questions"]),
        "payment_channels": list(order_spec["payment_channels"]),
        "amount_range": dict(order_spec["amount_range"]),
        "deal_stages": dict(order_spec["stage_map"]),
        "recent_business_cues": _sanitize_nested(sample_chat_cues),
    }
    atomic_write_json(playbook_path, playbook)

    p_cfg = persona_config(settings)
    merged_sigs: list[str] = []
    for phrase in [*p_cfg["signature_phrases"], *(owner_audit.get("top_phrases") or []), *mined_from_me_phrases]:
        sp = _clean_pub_str(str(phrase).strip())
        if sp and sp not in merged_sigs and "[REDACTED" not in sp:
            merged_sigs.append(sp)
        if len(merged_sigs) >= 15:
            break

    persona = {
        "schema_version": "2.0",
        "updated_at": now_iso(),
        "owner_name": p_cfg["owner_name"],
        "store_name": p_cfg["store_name"],
        "handle": p_cfg["handle"],
        "role_ar": p_cfg["role_ar"],
        "dialect": p_cfg["dialect"],
        "core_principles": [
            f"الرد بصيغة المتحدثة الأنثوية الواثقة بلسان «{p_cfg['owner_name']}» ({p_cfg['store_name']}) وليس أي هوية أخرى أو كلام آلي",
            "الرد بذكاء وسياق من المحادثة السابقة مع استيفاء الأسئلة الأساسية (المنصة/كونسول أم كمبيوتر، حالة الماركت، الكمية، التحويل عادي أم فوري)",
            f"استخدام المصطلحات الإنجليزية المعتمدة في السوق داخل العامية المصرية (PS4/PS5, Xbox, PC, {', '.join(order_spec['payment_channels'])}, Primary, Secondary, Full Account)",
            "عدم اختراع أسعار نهائية مالية غير موجودة في قاعدة التسعير؛ لو السؤال خارج الكتالوج أو تسعير حي يُحوّل لمراجعة الإدارة",
        ],
        "onboarding_questions": list(order_spec["onboarding_questions"]),
        "forbidden_reply_phrases": p_cfg["forbidden_reply_phrases"],
        "owner_reply_stats": {
            "total_owner_messages": owner_audit.get("total_owner_messages", 0),
            "top_signature_phrases": merged_sigs,
            "mined_from_me_top_phrases": _sanitize_nested(mined_from_me_phrases),
        },
        "owner_voice_style_samples": _sanitize_nested(owner_voice_insights[:8]),
        "recent_voice_style_samples": _sanitize_nested((owner_voice_insights or sample_voice_insights)[:8]),
    }
    atomic_write_json(persona_path, persona)

    vision_pats = {
        "schema_version": "1.0",
        "updated_at": now_iso(),
        "images_analyzed_total": images_done,
        "recent_vision_extractions": sample_vision_insights,
    }
    atomic_write_json(vision_pat_path, vision_pats)

    # Auto-glossary discovery check from newly transcribed raw voices
    added_glossary = _auto_discover_glossary_terms(root_path, settings, sample_voice_insights)
    mem_consol = consolidate_entity_memories(root_path)
    active_skills = list_active_skills_index(root_path)

    insights = {
        "schema_version": "1.0",
        "updated_at": now_iso(),
        "text_chats_compacted": text_chats_done,
        "media_chats_completed": media_chats_done,
        "ai_organized_chats": ai_organized_count,
        "voices_transcribed": voices_done,
        "images_analyzed": images_done,
        "topics_distribution": topic_counts,
        "auto_added_glossary_terms": added_glossary,
        "entity_memory_stats": mem_consol,
        "active_learned_skills_count": len(active_skills),
    }
    atomic_write_json(insights_path, insights)
    return insights


def _auto_discover_glossary_terms(
    root_path: pathlib.Path,
    settings: dict[str, Any],
    recent_texts: list[str],
) -> list[str]:
    """Detect recurring phonetic variants in transcripts and safely append non-duplicate rules to glossary.json."""
    vt_dir = root_path / settings.get("paths", {}).get("voice_transcriber_dir", "voice_transcriber")
    g_path = vt_dir / "glossary.json"
    if not (g_path.is_file() and recent_texts):
        return []

    candidate_pairs = [
        (["ويب اب", "الويب اب", "ويب أب"], "Web App"),
        (["انستباي", "انستا باي", "انستا باى"], "InstaPay"),
        (["فودافون كاش", "فودافون", "ڤودافون كاش"], "Vodafone Cash"),
        (["اكس بوكس", "إكس بوكس"], "Xbox"),
        (["تيلدا", "تيلده"], "Telda"),
        (["برايمري", "برايمرى"], "Primary"),
        (["سكندري", "سكندرى"], "Secondary"),
        (["يوسدتي", "يو اس دي تي"], "Binance USDT"),
    ]

    data = read_json(g_path, default={})
    entries = data.get("entries")
    if not isinstance(entries, list):
        return []

    existing_patterns = {_normalize_ar(p) for e in entries for p in (e.get("patterns") or [])}
    existing_canon = {str(e.get("replacement") or e.get("canonical") or "").lower() for e in entries}
    corpus = _normalize_ar(" ".join(recent_texts))
    added: list[str] = []

    next_num = len(entries) + 1
    for pats, canonical in candidate_pairs:
        if canonical.lower() in existing_canon:
            continue
        if any(_normalize_ar(p) in corpus for p in pats):
            new_pats = [p for p in pats if _normalize_ar(p) not in existing_patterns]
            if new_pats:
                entries.append({
                    "id": f"g_{next_num:03d}",
                    "patterns": new_pats,
                    "replacement": canonical,
                    "kind": "spelling",
                    "scope": "both",
                    "status": "confirmed",
                    "context_rules": [],
                    "hits": 0,
                    "note": "اكتشف تلقائياً من مراجعة اللوب",
                })
                existing_canon.add(canonical.lower())
                added.append(canonical)
                next_num += 1

    if added:
        data["entries"] = entries
        atomic_write_json(g_path, data)
    return added
