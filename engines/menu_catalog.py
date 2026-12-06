# -*- coding: utf-8 -*-
"""
Structured Business Menu Catalog & Unknown-Question Capture (DEC-014):
Replaces ad-hoc prose guessing with a deterministic "Restaurant Menu" catalog
of verified السنيورة / سنيورة شهد services (without ever inventing live prices),
while queuing genuinely uncovered customer questions for owner confirmation.
"""

from __future__ import annotations

import pathlib
import re
import threading
from typing import Any

_PENDING_Q_LOCK = threading.RLock()

from engines.domain_registry import get_order_flow_spec
from engines.store import atomic_write_json, load_settings, now_iso, read_json
from guards.persona_guard import persona_config
from guards.public_repo_sanitizer import active_public_rules, sanitize_public_text

PRICE_POLICY_TOKEN = "[يتحدد من تسعير الإدارة المعتمد وقت الطلب]"
_BASE_ORDER_SPEC = get_order_flow_spec(None)
DEFAULT_ONBOARDING_QUESTIONS = list(_BASE_ORDER_SPEC["onboarding_questions"])
DEFAULT_PAYMENT_CHANNELS = list(_BASE_ORDER_SPEC["payment_channels"])
DEFAULT_AMOUNT_RANGE = dict(_BASE_ORDER_SPEC["amount_range"])
DEFAULT_DEAL_STAGES = dict(_BASE_ORDER_SPEC["stage_map"])

_TRIVIAL_GREETINGS = {
    "السلام عليكم",
    "وعليكم السلام",
    "اهلا",
    "أهلا",
    "ازيك",
    "إزيك",
    "صباح الخير",
    "مساء الخير",
    "تمام",
    "شكرا",
    "شكراً",
    "تسلم",
    "ok",
    "hi",
    "hello",
}


def _norm_ar(text: str) -> str:
    cleaned = re.sub(r"[\u064b-\u065f\u0670\u0640]", "", (text or "").strip().lower())
    return cleaned.translate(str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ة": "ه", "ى": "ي"}))


DEFAULT_MENU_CATEGORIES: list[dict[str, Any]] = [
    {
        "category_id": "coins_fc",
        "title_ar": "شراء وبيع كوينز EA FC (PS4 / PS5 / Xbox / PC)",
        "items": [
            {
                "item_id": "coins_buy",
                "name_ar": "شراء كوينز للعميل",
                "intent": "buy_coins",
                "platforms": ["PS4/PS5", "Xbox", "PC"],
                "transfer_modes": ["فوري (~ساعة واحدة)", "عادي (~24 ساعة)"],
                "required_slots": ["direction", "platform", "market_open", "amount", "transfer_type", "payment_method"],
                "price_policy": PRICE_POLICY_TOKEN,
            },
            {
                "item_id": "coins_sell",
                "name_ar": "بيع كوينز لينا (عملاء وتجار)",
                "intent": "sell_coins",
                "platforms": ["PS4/PS5", "Xbox", "PC"],
                "transfer_modes": ["فوري (~ساعة بعد النقل)", "عادي (~24 ساعة - أسبوع حسب الاتفاق)"],
                "required_slots": ["direction", "platform", "market_open", "amount", "transfer_type", "payment_method"],
                "price_policy": PRICE_POLICY_TOKEN,
            },
        ],
    },
    {
        "category_id": "accounts_sharing",
        "title_ar": "حسابات الألعاب والتضمين واشتراكات الستور",
        "items": [
            {
                "item_id": "acc_full",
                "name_ar": "Full Account (إيميل أساسي كامل)",
                "intent": "accounts_sharing",
                "platforms": ["PS4", "PS5", "Xbox"],
                "required_slots": ["platform", "account_tier"],
                "security_requirement": "تجهيز Backup Codes وتأمين الإيميل بعد التسليم",
                "price_policy": PRICE_POLICY_TOKEN,
            },
            {
                "item_id": "acc_primary",
                "name_ar": "Primary Share (تفعيل رئيسي)",
                "intent": "accounts_sharing",
                "platforms": ["PS4", "PS5", "Xbox"],
                "required_slots": ["platform", "account_tier"],
                "price_policy": PRICE_POLICY_TOKEN,
            },
            {
                "item_id": "acc_secondary",
                "name_ar": "Secondary Share (تفعيل ثانوي)",
                "intent": "accounts_sharing",
                "platforms": ["PS4", "PS5", "Xbox"],
                "required_slots": ["platform", "account_tier"],
                "price_policy": PRICE_POLICY_TOKEN,
            },
            {
                "item_id": "acc_ps_plus",
                "name_ar": "اشتراكات PlayStation Plus & EA Play",
                "intent": "accounts_sharing",
                "platforms": ["PS4", "PS5"],
                "required_slots": ["platform"],
                "price_policy": PRICE_POLICY_TOKEN,
            },
        ],
    },
    {
        "category_id": "fut_boosting_challenges",
        "title_ar": "لعب ماتشات FUT Champions والتحديات",
        "items": [
            {
                "item_id": "fut_champs",
                "name_ar": "Champions Finals (Rank 1 - 5) & Division Rivals & Squad Battles & SBC",
                "intent": "fut_boosting_challenges",
                "platforms": ["PS4/PS5", "Xbox", "PC"],
                "required_slots": ["platform"],
                "price_policy": PRICE_POLICY_TOKEN,
            }
        ],
    },
    {
        "category_id": "digital_cards_store",
        "title_ar": "بطاقات الشحن وكروت الستور والوساطة",
        "items": [
            {
                "item_id": "gift_cards",
                "name_ar": "Razer Gold / PSN / Xbox / Google Play / iTunes",
                "intent": "digital_cards_store",
                "regions": ["US", "UAE", "Global"],
                "required_slots": ["payment_method"],
                "price_policy": PRICE_POLICY_TOKEN,
            }
        ],
    },
    {
        "category_id": "snipe_wholesale",
        "title_ar": "تجارة الجملة والسنايب وشغل الـ Web App",
        "items": [
            {
                "item_id": "snipe_stock",
                "name_ar": "استلام استوكات التجار والموردين يومياً",
                "intent": "snipe_wholesale",
                "platforms": ["Xbox", "PC", "PS4/PS5"],
                "required_slots": ["platform"],
                "price_policy": PRICE_POLICY_TOKEN,
            }
        ],
    },
]

DEFAULT_MENU_FAQS: list[dict[str, Any]] = [
    {
        "faq_id": "faq-mediation-guarantee",
        "intent": "safety_assurance",
        "keywords": ["ضمان", "مضمون", "وسيطه", "وسيط", "امان", "امانكم", "نصب"],
        "question_ar": "هل الشغل مضمون وبوساطة؟",
        "answer_ar": (
            "نورتني مكانك #سنيورة_شهد 👑\n"
            "انا وسيطه ومش بسلم ولا بحاسب غير لما اضمن حق الطرفين 🛡️\n"
            "التحويلات بتتم بطرق مجربة مع مراعاة أمان الأكونت وضريبة سوق EA 5%."
        ),
    },
    {
        "faq_id": "faq-transfer-modes",
        "intent": "transfer_speed",
        "keywords": ["الفرق بين", "عادي ولا فوري", "فوري ولا عادي", "بياخد وقت", "مدة التحويل", "قد ايه"],
        "question_ar": "الفرق بين التحويل العادي والفوري؟",
        "answer_ar": (
            "عندنا نظامين شغل واضحين يا غالي:\n"
            "🔹 **الفوري:** تسليم سريع خلال ساعة تقريباً وتحويل الحساب بعد النقل على طول.\n"
            "🔹 **العادي:** بياخد حتى 24 ساعة (أو حسب جدول التسوية الأسبوعي للموردين) وبشروط تسعير مختلفة.\n"
            "حددلي بس:\n1. كونسول ولا كمبيوتر؟\n2. هل الماركت مفتوح؟\n3. كم الكمية لديك؟"
        ),
    },
    {
        "faq_id": "faq-payment-methods",
        "intent": "payment_methods",
        "keywords": ["طرق الدفع", "بتستلموا على ايه", "بتحولوا على ايه", "انستاباي", "فودافون", "تيلدا", "usdt"],
        "question_ar": "إيه طرق الدفع والاستلام المتاحة؟",
        "answer_ar": (
            "﮼تمام ✅ متاح معانا كل القنوات المعتمدة:\n"
            "🔹 InstaPay\n"
            "🔹 Vodafone Cash / Etisalat Cash / Orange Cash / WE Pay\n"
            "🔹 Telda وتحويل بنكي مباشر\n"
            "🔹 Binance USDT (Crypto)\n"
            "اول ما تأكدلي الكمية والمنصة ابعتلك بيانات التحويل المعتمدة حالاً."
        ),
    },
    {
        "faq_id": "faq-onboarding-checklist",
        "intent": "sell_coins",
        "keywords": ["اول مره", "ازاي ابيع", "الشروط", "خطوات البيع", "المطلوب ايه"],
        "question_ar": "إيه الخطوات والشروط المطلوبة للبدء؟",
        "answer_ar": (
            "أهلاً بيك في #سنيورة_شهد 👑 عشان أبدأ معاك فوراً بدون أي تأخير، جاوبني على الـ 3 نقط دول:\n"
            "1. كونسول ولا كمبيوتر؟\n"
            "2. هل الماركت مفتوح؟\n"
            "3. كم الكمية لديك؟\n"
            "وهقولك بعدها فوراً أنسب طريقة تحويل والتسعير المعتمد النهارده."
        ),
    },
    {
        "faq_id": "faq-market-open",
        "intent": "market_access",
        "keywords": ["هل الماركت مفتوح", "الماركت مقفول", "السوق مفتوح", "يعني ايه الماركت", "ماركت الويب اب", "transfer market"],
        "question_ar": "ليه لازم الماركت يكون مفتوح؟",
        "answer_ar": (
            "نورتني في #سنيورة_شهد 👑 فتح الـ Transfer Market على الـ Web App أو التطبيق مطلوب عشان نقل الكوينز يتم بأمان وبالطريقة المناسبة.\n"
            "قولي منصتك إيه والكمية كام، وأنا أوضحلك الخطوة الأنسب."
        ),
    },
    {
        "faq_id": "faq-working-hours",
        "intent": "working_hours",
        "keywords": ["مواعيد العمل", "شغالين امتى", "بتردوا امتى", "موجودين", "فاتحين دلوقتي", "ساعات العمل"],
        "question_ar": "مواعيد العمل والرد إمتى؟",
        "answer_ar": (
            "موجودين يومياً في #سنيورة_شهد 👑 وبنرد على الطلبات بسرعة حسب ترتيب وصولها.\n"
            "اكتبلي طلبك مباشرة بالمنصة والكمية وأنا أتابعه معاك."
        ),
    },
    {
        "faq_id": "faq-minimum-quantity",
        "intent": "min_quantity",
        "keywords": ["اقل كميه", "الحد الادنى", "اقل حاجه كام", "تشتري 50k", "بدايه كام", "اقل عدد"],
        "question_ar": "إيه أقل كمية للشغل؟",
        "answer_ar": (
            "الشغل في #سنيورة_شهد 👑 بيبدأ من شريحة 50K، وبعدها 500K وشرائح من 1M لحد 50M حسب المنصة.\n"
            "قولي منصتك والكمية المتاحة وأنا أحددلك الشريحة المناسبة بدون أي سعر غير معتمد."
        ),
    },
]


def _menu_path(root_path: pathlib.Path, settings: dict[str, Any]) -> pathlib.Path:
    rel = str((settings.get("knowledge_mining") or {}).get("business_menu_file") or "archive/knowledge/business_menu_schema.json")
    return (root_path / rel).resolve()


def _pending_questions_path(root_path: pathlib.Path, settings: dict[str, Any]) -> pathlib.Path:
    rel = str(
        (settings.get("knowledge_mining") or {}).get("pending_owner_questions_file")
        or "state/pending_owner_questions.json"
    )
    return (root_path / rel).resolve()


def sync_business_menu_catalog(root: str | pathlib.Path) -> dict[str, Any]:
    """Generate/refresh the structured Restaurant-Menu catalog JSON from config + mined telemetry."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    p_cfg = persona_config(settings)
    k_cfg = settings.get("knowledge_mining") or {}
    pricing_hist = read_json(root_path / k_cfg.get("pricing_history_file", "archive/knowledge/pricing_history.json"), default={})
    faq_doc = read_json(root_path / k_cfg.get("faq_file", "archive/knowledge/faq_patterns.json"), default={})

    pub_rules = active_public_rules(root_path)

    def _clean(obj: Any) -> Any:
        if isinstance(obj, str):
            c, _ = sanitize_public_text(obj, rules=pub_rules)
            return c
        if isinstance(obj, list):
            return [_clean(x) for x in obj]
        if isinstance(obj, dict):
            return {k: _clean(v) for k, v in obj.items()}
        return obj

    records = pricing_hist.get("records") if isinstance(pricing_hist, dict) else []
    payments_telemetry: dict[str, Any] = {}
    platforms_telemetry: dict[str, Any] = {}
    for rec in records or []:
        if isinstance(rec, dict) and rec.get("record_id") == "MKT-PAYMENTS":
            payments_telemetry = dict(rec.get("payment_method_mentions") or {})
        elif isinstance(rec, dict) and rec.get("record_id") == "MKT-PLATFORMS":
            platforms_telemetry = dict(rec.get("platform_mentions") or {})

    order_spec = get_order_flow_spec(settings)
    cats = []
    for cat in DEFAULT_MENU_CATEGORIES:
        cat_copy = dict(cat)
        if cat_copy.get("category_id") == "coins_fc":
            new_items = []
            for item in cat_copy.get("items", []):
                item_copy = dict(item)
                item_copy["required_slots"] = list(order_spec["required_slots"])
                new_items.append(item_copy)
            cat_copy["items"] = new_items
        cats.append(cat_copy)

    catalog = {
        "schema_version": "1.0",
        "updated_at": now_iso(),
        "order_flow_fingerprint": order_spec["config_fingerprint"],
        "store_name": p_cfg["store_name"],
        "owner_name": p_cfg["owner_name"],
        "handle": p_cfg["handle"],
        "pricing_policy": PRICE_POLICY_TOKEN,
        "onboarding_questions": list(order_spec["onboarding_questions"]),
        "payment_channels": list(order_spec["payment_channels"]),
        "amount_range": dict(order_spec["amount_range"]),
        "deal_stages": dict(order_spec["stage_map"]),
        "categories": _clean(cats),
        "faq_entries": _clean(DEFAULT_MENU_FAQS),
        "telemetry_summary": {
            "platforms": platforms_telemetry,
            "payment_channels": payments_telemetry,
            "faq_patterns_count": len(faq_doc.get("patterns", [])) if isinstance(faq_doc, dict) else 0,
        },
        "pending_questions_file": str(k_cfg.get("pending_owner_questions_file") or "state/pending_owner_questions.json"),
    }
    out_path = _menu_path(root_path, settings)
    atomic_write_json(out_path, catalog)
    return {
        "ok": True,
        "menu_file": str(out_path),
        "categories_count": len(catalog["categories"]),
        "faq_entries_count": len(catalog["faq_entries"]),
    }


def lookup_menu_answer(
    root: str | pathlib.Path,
    user_text: str,
    *,
    intent: str = "",
    menu_doc: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Look up a verified FAQ or catalog entry matching user_text without fabricating cash prices."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    doc = menu_doc if isinstance(menu_doc, dict) and menu_doc.get("faq_entries") else read_json(_menu_path(root_path, settings), default={})
    faqs = doc.get("faq_entries") or DEFAULT_MENU_FAQS
    norm_u = _norm_ar(user_text)
    if not norm_u:
        return None

    best_faq: dict[str, Any] | None = None
    best_score = 0
    for faq in faqs:
        faq_intent = str(faq.get("intent") or "")
        if intent and intent not in {"general_support", ""} and faq_intent != intent:
            continue
        kws = [str(k) for k in (faq.get("keywords") or []) if k]
        hits = sum(1 for kw in kws if _norm_ar(kw) in norm_u)
        if intent and faq_intent == intent and hits > 0:
            hits += 2
        if hits > best_score:
            best_score = hits
            best_faq = faq

    if best_faq and best_score >= 1:
        return {
            "kind": "faq",
            "id": best_faq.get("faq_id", ""),
            "intent": best_faq.get("intent", intent or "general_support"),
            "title_ar": best_faq.get("question_ar", ""),
            "answer_ar": best_faq.get("answer_ar", ""),
        }
    return None


def log_pending_owner_question(
    root: str | pathlib.Path,
    *,
    user_id: int,
    question_text: str,
    detected_intent: str = "general_support",
) -> dict[str, Any]:
    """Append genuinely unknown customer questions (never trivial greetings) for owner review."""
    raw_norm = _norm_ar(question_text)
    if len(raw_norm) < 8 or raw_norm in _TRIVIAL_GREETINGS:
        return {"logged": False, "reason": "trivial_or_short"}

    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    q_path = _pending_questions_path(root_path, settings)

    # Redact secrets/tokens/phones/prices first so dedup compares normalized stored text consistently
    cleaned_q, _ = sanitize_public_text(question_text.strip())
    stored_q = cleaned_q[:400]
    norm_q = _norm_ar(stored_q)
    if len(norm_q) < 4:
        return {"logged": False, "reason": "trivial_or_short"}

    with _PENDING_Q_LOCK:
        data = read_json(q_path, default={})
        if not isinstance(data, dict) or not isinstance(data.get("items"), list):
            data = {"schema_version": "1.0", "updated_at": "", "items": []}

        items: list[dict[str, Any]] = data["items"]
        for item in items:
            if _norm_ar(str(item.get("question_text") or "")) == norm_q:
                item["hits"] = int(item.get("hits", 1)) + 1
                item["last_seen_at"] = now_iso()
                data["updated_at"] = item["last_seen_at"]
                atomic_write_json(q_path, data)
                return {"logged": True, "deduped": True, "hits": item["hits"], "path": str(q_path)}

        entry = {
            "question_id": f"PQ-{len(items) + 1:04d}",
            "question_text": stored_q,
            "detected_intent": detected_intent,
            "sample_user_hash": f"u_{abs(int(user_id)) % 100000:05d}",
            "hits": 1,
            "status": "pending_owner_answer",
            "created_at": now_iso(),
            "last_seen_at": now_iso(),
        }
        items.append(entry)
        data["updated_at"] = entry["created_at"]
        atomic_write_json(q_path, data)
        return {"logged": True, "deduped": False, "question_id": entry["question_id"], "path": str(q_path)}
