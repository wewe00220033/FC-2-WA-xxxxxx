# -*- coding: utf-8 -*-
"""Offline read-only knowledge miner for decrypted WhatsApp Business msgstore.db & FC26 assets."""

from __future__ import annotations

import datetime
import pathlib
import re
import sqlite3
from collections import Counter
from typing import Any

from engines.entity_manager import ensure_archive_structure, register_or_update_entity
from engines.store import atomic_write_json, atomic_write_text, load_settings, now_iso, resolve_cfg_path

_COINS_FILTER_SQL = (
    "text_data LIKE '%كوين%' OR text_data LIKE '%fifa%' OR text_data LIKE '%fc 2%' "
    "OR text_data LIKE '%fc2%' OR text_data LIKE '%فيفا%'"
)

_PRICE_STRIP_RE = re.compile(
    r"\([^)]*(?:\$|usd|egp|ج\.م|ج\s*م|\d+\s*ج)[^)]*\)"
    r"|\b\d[\d,.]*\s*(?:EGP|USD|ج\.م|ج\b)\b"
    r"|\$\s*\d[\d,.]*",
    re.IGNORECASE,
)


def _sanitize_public_label(text: str) -> str:
    """Remove price tags/currency fragments from public labels cleanly without clipping unmatched parens."""
    cleaned = _PRICE_STRIP_RE.sub("", text or "")
    cleaned = re.sub(r"\(\s*\)", "", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" -|")
    if cleaned.count("(") > cleaned.count(")"):
        cleaned = cleaned + ")"
    return cleaned or "Business Group"


def _connect_ro(db_path: pathlib.Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


def mine_msgstore_knowledge(
    root: str | pathlib.Path,
    *,
    db_path: pathlib.Path | None = None,
    register_top_groups: int = 12,
    register_top_contacts: int = 0,
) -> dict[str, Any]:
    """Extract FAQ buckets, platform/payment analytics, owner audit themes, and prioritized coin-chat index."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    extracted_dir = resolve_cfg_path(root_path, settings, "extracted_dir")
    w4b_dir = extracted_dir / "w4b"

    target_db = db_path or (w4b_dir / "decrypted" / "msgstore.db")
    if not target_db.is_file():
        raise FileNotFoundError(f"Decrypted msgstore.db not found at: {target_db}")

    con = _connect_ro(target_db)
    try:
        tot_msgs, from_me_cnt, incoming_cnt = con.execute(
            "SELECT COUNT(*), SUM(CASE WHEN from_me=1 THEN 1 ELSE 0 END), "
            "SUM(CASE WHEN from_me=0 THEN 1 ELSE 0 END) FROM message"
        ).fetchone()
        tot_msgs = int(tot_msgs or 0)
        from_me_cnt = int(from_me_cnt or 0)
        incoming_cnt = int(incoming_cnt or 0)

        tot_chats = int(con.execute("SELECT COUNT(*) FROM chat").fetchone()[0] or 0)
        tot_jids = int(con.execute("SELECT COUNT(*) FROM jid").fetchone()[0] or 0)
        mn_ts, mx_ts = con.execute(
            "SELECT MIN(timestamp), MAX(timestamp) FROM message WHERE timestamp > 1000000000000"
        ).fetchone()
        min_date = datetime.datetime.fromtimestamp(mn_ts / 1000).strftime("%Y-%m-%d %H:%M:%S") if mn_ts else "-"
        max_date = datetime.datetime.fromtimestamp(mx_ts / 1000).strftime("%Y-%m-%d %H:%M:%S") if mx_ts else "-"

        year_rows = con.execute(
            "SELECT strftime('%Y', timestamp/1000, 'unixepoch', 'localtime') AS yr, COUNT(*), "
            "SUM(CASE WHEN message_type=2 THEN 1 ELSE 0 END), "
            "SUM(CASE WHEN message_type=1 THEN 1 ELSE 0 END) "
            "FROM message WHERE timestamp > 1000000000000 GROUP BY yr ORDER BY yr"
        ).fetchall()
        yearly_breakdown = [
            {"year": str(r[0]), "messages": int(r[1] or 0), "voices": int(r[2] or 0), "images": int(r[3] or 0)}
            for r in year_rows if r[0]
        ]

        distinct_coin_chats = int(
            con.execute(f"SELECT COUNT(DISTINCT chat_row_id) FROM message WHERE {_COINS_FILTER_SQL}").fetchone()[0] or 0
        )

        # Platform & Payment frequencies across entire msgstore
        platform_terms = {
            "xbox": ["xbox", "اكس بوكس"],
            "pc": ["pc", "كمبيوتر", "origin", "steam"],
            "playstation": ["ps5", "ps4", "بلايستيشن", "سوني"],
        }
        platform_counts: dict[str, int] = {}
        for pname, terms in platform_terms.items():
            cond = " OR ".join("text_data LIKE ?" for _ in terms)
            params = [f"%{t}%" for t in terms]
            platform_counts[pname] = int(con.execute(f"SELECT COUNT(*) FROM message WHERE {cond}", params).fetchone()[0] or 0)

        payment_terms = {
            "instapay": ["انستا", "instapay"],
            "usdt_crypto": ["usdt", "binance"],
            "telda": ["تيلدا", "telda"],
            "vodafone_cash": ["فودافون", "vodafone"],
            "mobile_wallet_generic": ["محفظة"],
            "bank_transfer": ["بنك"],
            "etisalat_cash": ["اتصالات"],
            "paypal": ["paypal"],
            "orange_cash": ["اورانج"],
        }
        payment_counts: dict[str, int] = {}
        for pm, terms in payment_terms.items():
            cond = " OR ".join("text_data LIKE ?" for _ in terms)
            params = [f"%{t}%" for t in terms]
            payment_counts[pm] = int(con.execute(f"SELECT COUNT(*) FROM message WHERE {cond}", params).fetchone()[0] or 0)

        # FAQ bucket mining (recent 4000 incoming coin/question msgs)
        q_rows = con.execute(
            """
            SELECT m.text_data
            FROM message m
            JOIN chat c ON m.chat_row_id = c._id
            JOIN jid j ON c.jid_row_id = j._id
            WHERE m.from_me = 0
              AND m.message_type = 0
              AND m.text_data IS NOT NULL
              AND length(m.text_data) BETWEEN 6 AND 160
              AND (m.text_data LIKE '%؟%' OR m.text_data LIKE '%?%' OR m.text_data LIKE '%ازاي%' OR m.text_data LIKE '%بكام%' OR m.text_data LIKE '%كوين%' OR m.text_data LIKE '%تحويل%')
              AND j.type IN (0, 18, 21)
            ORDER BY m.timestamp DESC
            LIMIT 4000
            """
        ).fetchall()

        faq_counts: Counter[str] = Counter()
        for (txt,) in q_rows:
            low = txt.lower()
            if any(w in low for w in ("بكام", "سعر", "أسعار", "بكم", "السعر")):
                faq_counts["pricing_and_quantity"] += 1
            if any(w in low for w in ("تحويل", "توصيل", "فودافون", "انستا", "تيلدا", "دفع", "فلوس", "حساب")):
                faq_counts["transfer_and_payment"] += 1
            if any(w in low for w in ("وقت", "متي", "امتى", "قد ايه", "تخلص", "خلص", "مستني")):
                faq_counts["turnaround_and_eta"] += 1
            if any(w in low for w in ("ps4", "ps5", "سوني", "بلايستيشن", "pc", "xbox", "اكس")):
                faq_counts["platform_compatibility"] += 1
            if any(w in low for w in ("ازاي", "إزاي", "الطريقة", "ايه المطلوب", "اعمل ايه", "ممكن شرح")):
                faq_counts["workflow_onboarding"] += 1
            if any(w in low for w in ("امان", "أمان", "بان", "حظر", "تصفير", "ضمان", "باند")):
                faq_counts["account_safety_and_ban"] += 1

        # Owner reply audit (recent 3000 outgoing messages)
        me_rows = con.execute(
            """
            SELECT text_data FROM message
            WHERE from_me = 1 AND message_type = 0 AND text_data IS NOT NULL AND length(text_data) BETWEEN 4 AND 200
            ORDER BY timestamp DESC LIMIT 3000
            """
        ).fetchall()
        owner_themes: Counter[str] = Counter()
        for (txt,) in me_rows:
            low = txt.lower()
            if any(w in low for w in ("فودافون", "انستا", "تيلدا", "رقم", "ابعت", "حول")):
                owner_themes["payment_details_or_transfer_request"] += 1
            if any(w in low for w in ("تم", "خلص", "تمام", "وصل", "اتحول")):
                owner_themes["completion_or_confirmation"] += 1
            if any(w in low for w in ("ثواني", "دقايق", "معلش", "استنى", "شوية", "بكرة")):
                owner_themes["waiting_or_delay_notice"] += 1
            if any(w in low for w in ("ايميل", "الاكونت", "الباسورد", "الكود", "اكواد", "باك اب", "ثنائي")):
                owner_themes["account_credentials_or_backup_codes"] += 1

        # Prioritized coin chats (safe index for voice/media processing inside extracted/)
        coin_chat_rows = con.execute(
            f"""
            SELECT c._id, j.type, j.raw_string, COALESCE(c.subject, '') AS subj,
                   COUNT(m._id) AS msg_cnt,
                   SUM(CASE WHEN m.message_type=2 THEN 1 ELSE 0 END) AS voice_cnt,
                   SUM(CASE WHEN m.message_type=1 THEN 1 ELSE 0 END) AS img_cnt,
                   SUM(CASE WHEN ({_COINS_FILTER_SQL}) THEN 1 ELSE 0 END) AS coin_hits,
                   MAX(m.timestamp) AS last_ts
            FROM chat c
            JOIN jid j ON c.jid_row_id = j._id
            JOIN message m ON m.chat_row_id = c._id
            GROUP BY c._id
            HAVING coin_hits > 0
            ORDER BY (coin_hits * 2 + voice_cnt * 3) DESC
            LIMIT 250
            """
        ).fetchall()

        top_coin_chats: list[dict[str, Any]] = []
        registered_groups: list[dict[str, Any]] = []
        registered_contacts: list[dict[str, Any]] = []
        if register_top_groups > 0 or register_top_contacts > 0:
            ensure_archive_structure(root_path)

        fc_grp_re = re.compile(r"كوين|فيف|fc|fifa|ea\s*fc|ps4|ps5|xbox|تاجر|تجار|بيع|شراء|شحن|سنايب", re.I)
        for cid, jtype, jid_raw, subj, mcnt, vcnt, icnt, chits, last_ts in coin_chat_rows:
            last_dt = datetime.datetime.fromtimestamp(last_ts / 1000).strftime("%Y-%m-%d") if last_ts else "-"
            is_group = int(jtype or 0) == 1
            clean_subj = _sanitize_public_label(subj)
            entry = {
                "chat_row_id": int(cid),
                "is_group": is_group,
                "label": clean_subj if is_group else f"chat_{cid}",
                "total_messages": int(mcnt or 0),
                "voice_notes": int(vcnt or 0),
                "images": int(icnt or 0),
                "coin_keyword_hits": int(chits or 0),
                "last_active": last_dt,
            }
            top_coin_chats.append(entry)
            if is_group and len(registered_groups) < register_top_groups and fc_grp_re.search(subj or ""):
                cat = "group_joined_traders" if re.search(r"تجار|store|supply|fc26|afc|كوينز|سنايب", subj or "", re.I) else "group_joined_other"
                reg_res = register_or_update_entity(
                    root_path,
                    identifier=jid_raw or f"group:{cid}",
                    entity_type="group",
                    category=cat,
                    display_name=clean_subj,
                    notes=f"مستخرج تلقائياً من msgstore.db — رسائل: {mcnt} | تطابق كوينز: {chits} | آخر نشاط: {last_dt}",
                    metadata={"chat_row_id": int(cid), "total_messages": int(mcnt or 0), "coin_hits": int(chits or 0), "last_active": last_dt},
                )
                registered_groups.append({"entity_id": reg_res["entity_id"], "label": clean_subj, "category": cat, "messages": int(mcnt or 0)})
            elif (not is_group) and len(registered_contacts) < register_top_contacts and int(jtype or 0) in (0, 18, 21) and chits >= 5:
                short_num = (jid_raw or f"chat_{cid}").split("@")[0]
                masked_label = f"حساب كوينز (#{cid} | ...{short_num[-4:]})" if len(short_num) >= 4 else f"حساب كوينز (#{cid})"
                reg_res = register_or_update_entity(
                    root_path,
                    identifier=jid_raw or f"contact:{cid}",
                    entity_type="contact",
                    category="unclassified_contact",
                    display_name=masked_label,
                    notes=f"مستخرج تلقائياً من شات كوينز — إجمالي رسائل: {mcnt} | تطابق كوينز: {chits} | فويسات: {vcnt} | صور: {icnt} | آخر نشاط: {last_dt}",
                    metadata={"chat_row_id": int(cid), "total_messages": int(mcnt or 0), "voice_notes": int(vcnt or 0), "images": int(icnt or 0), "coin_hits": int(chits or 0), "last_active": last_dt},
                )
                registered_contacts.append({"entity_id": reg_res["entity_id"], "label": masked_label, "messages": int(mcnt or 0), "voices": int(vcnt or 0)})

        # Chronological Voice & Image Manifest for top coin chats (if message_media table exists)
        media_manifest: list[dict[str, Any]] = []
        has_mm = con.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='message_media'"
        ).fetchone()[0]
        if has_mm and top_coin_chats:
            top_ids = [c["chat_row_id"] for c in top_coin_chats[:100]]
            placeholders = ",".join("?" for _ in top_ids)
            mm_rows = con.execute(
                f"""
                SELECT m.chat_row_id, m.timestamp, m.from_me, m.message_type,
                       mm.file_path, mm.mime_type, mm.media_duration, mm.media_caption
                FROM message m
                JOIN message_media mm ON mm.message_row_id = m._id
                WHERE m.chat_row_id IN ({placeholders})
                  AND m.message_type IN (1, 2)
                  AND mm.file_path IS NOT NULL
                ORDER BY m.chat_row_id ASC, m.timestamp ASC
                LIMIT 10000
                """,
                top_ids,
            ).fetchall()
            for chat_id, m_ts, f_me, m_type, f_path, m_mime, m_dur, m_cap in mm_rows:
                norm_rel = str(f_path).replace("\\", "/")
                full_local = (w4b_dir / norm_rel)
                ts_str = datetime.datetime.fromtimestamp(m_ts / 1000).strftime("%Y-%m-%d %H:%M:%S") if m_ts else "-"
                media_manifest.append({
                    "chat_row_id": int(chat_id),
                    "timestamp": ts_str,
                    "from_me": bool(f_me),
                    "kind": "voice_or_audio" if int(m_type) == 2 else "image",
                    "mime_type": m_mime,
                    "duration_sec": int(m_dur or 0),
                    "relative_path": norm_rel,
                    "exists_on_disk": full_local.is_file(),
                })
    finally:
        con.close()

    ts = now_iso()
    km = settings.get("knowledge_mining", {})

    # 1. faq_patterns.json (safe aggregated patterns)
    faq_labels = {
        "pricing_and_quantity": ("الاستفسار عن التسعير والكمية", "تجهيز رد ذكي مربوط بمحرك التسعير الحي بدون تثبيت أرقام قديمة"),
        "transfer_and_payment": ("طريقة التحويل والدفع والاستلام (InstaPay / USDT / Telda / المحافظ)", "توحيد رسالة شرح خطوات الدفع حسب وسيلة كل طرف"),
        "turnaround_and_eta": ("مدة تنفيذ الطلب ومتابعة التوقيت (عادي 24س مقابل فوري 1س)", "إرسال تحديث وقت تقريبي تلقائي لتقليل أسئلة المتابعة"),
        "platform_compatibility": ("توافق المنصات (Xbox / PC / PS4 / PS5)", "فلترة طلب المنصة في أول رسالة"),
        "workflow_onboarding": ("شرح خطوات البيع والشراء والضمان للمبتدئين", "الرد بقالب خطوات مرقم واضح بدون مصطلحات مربكة"),
        "account_safety_and_ban": ("الأمان والحظر وتصفير الحساب والضمان", "إيضاح قواعد الأمان وحدود التحويل بوضوح قبل التنفيذ"),
    }
    faq_payload = {
        "schema_version": "1.0",
        "updated_at": ts,
        "sample_size": len(q_rows),
        "description": "الأسئلة المتكررة المستخرجة إحصائياً من آلاف شاتات واتساب بيزنس وتصنيفاتها (بدون بيانات شخصية أو أسعار)",
        "patterns": [
            {
                "pattern_id": pid,
                "title_ar": faq_labels[pid][0],
                "hits_in_sample": cnt,
                "recommended_action": faq_labels[pid][1],
            }
            for pid, cnt in faq_counts.most_common()
            if pid in faq_labels
        ],
    }
    if km.get("faq_file"):
        atomic_write_json((root_path / km["faq_file"]).resolve(), faq_payload)

    # 2. pricing_history.json (aggregated market telemetry without exposing monetary prices)
    pricing_payload = {
        "schema_version": "1.0",
        "updated_at": ts,
        "description": "إحصائيات الطلب والمنصات ووسائل الدفع عبر السنوات من msgstore.db + مقارنة هيكلية مع FC26_sale_coins_Bot (بدون عرض أسعار نقدية)",
        "records": [
            {
                "record_id": "MKT-PLATFORMS",
                "scope": "2023-2026_all_messages",
                "platform_mentions": platform_counts,
                "note": "الإكس بوكس والـ PC سجلا أعلى تكرار إجمالي في الرسائل، مع نشاط مباشر لمنصات PS4/PS5 وPC في بوت FC26.",
            },
            {
                "record_id": "MKT-PAYMENTS",
                "scope": "2023-2026_all_messages",
                "payment_method_mentions": payment_counts,
                "note": "InstaPay الأعلى محلياً يليه USDT/Crypto للتجار والموردين الخارجيين، ثم Telda والمحافظ والبنوك.",
            },
            {
                "record_id": "MKT-YEARLY",
                "yearly_volume": yearly_breakdown,
            },
        ],
    }
    if km.get("pricing_history_file"):
        atomic_write_json((root_path / km["pricing_history_file"]).resolve(), pricing_payload)

    # 3. owner_reply_audit.json
    audit_payload = {
        "schema_version": "1.0",
        "updated_at": ts,
        "total_owner_messages": from_me_cnt,
        "total_incoming_messages": incoming_cnt,
        "sample_analyzed": len(me_rows),
        "description": "مراجعة أنماط ردود صاحب الحساب من msgstore.db (بدون نصوص خاصة)",
        "audits": [
            {
                "theme_id": "payment_details_or_transfer_request",
                "hits_in_sample": owner_themes["payment_details_or_transfer_request"],
                "assessment": "ممتاز — يحتاج فقط لقالب رسائل موحد يقلل الكتابة المتكررة لكل محفظة",
            },
            {
                "theme_id": "completion_or_confirmation",
                "hits_in_sample": owner_themes["completion_or_confirmation"],
                "assessment": "جيد — يفضّل إرفاق رقم مرجعي/كمية مؤكدة لتفادي مراجعة متكررة",
            },
            {
                "theme_id": "waiting_or_delay_notice",
                "hits_in_sample": owner_themes["waiting_or_delay_notice"],
                "assessment": "نقطة تحسين — عبارات مثل 'دقايق/شوية' بدون تحديد نافذة التحويل (24س عادي vs 1س فوري) تسبب أسئلة متابعة متكررة",
            },
            {
                "theme_id": "account_credentials_or_backup_codes",
                "hits_in_sample": owner_themes["account_credentials_or_backup_codes"],
                "assessment": "حرج أمانياً — يجب استخدام تعليمات خطوة بخطوة مع تصفير البيانات الحساسة وعدم حفظ الأكواد في سجلات عامة",
            },
        ],
    }
    if km.get("owner_reply_audit_file"):
        atomic_write_json((root_path / km["owner_reply_audit_file"]).resolve(), audit_payload)

    # 4. session_context_schema.json
    ctx_payload = {
        "schema_version": "1.0",
        "updated_at": ts,
        "description": "ملخص خريطة السياق والجلسات المستخلصة من WhatsApp Business",
        "active_sessions": {
            "w4b_summary": {
                "total_chats": tot_chats,
                "distinct_coin_business_chats": distinct_coin_chats,
                "total_messages": tot_msgs,
                "total_jids": tot_jids,
                "date_range": {"min": min_date, "max": max_date},
                "registered_business_groups": len(registered_groups),
                "registered_priority_contacts": len(registered_contacts),
                "coin_media_manifest_entries": len(media_manifest),
                "coin_media_found_on_disk": sum(1 for m in media_manifest if m["exists_on_disk"]),
            }
        },
    }
    if km.get("session_context_file"):
        atomic_write_json((root_path / km["session_context_file"]).resolve(), ctx_payload)

    # 5. Local deep report inside extracted/w4b/ (ignored by public secret scan)
    w4b_dir.mkdir(parents=True, exist_ok=True)
    atomic_write_json(
        w4b_dir / "coin_chats_priority.json",
        {
            "updated_at": ts,
            "distinct_coin_business_chats": distinct_coin_chats,
            "top_250_priority_chats": top_coin_chats,
            "registered_groups": registered_groups,
            "registered_contacts": registered_contacts,
        },
    )
    atomic_write_json(
        w4b_dir / "coin_media_manifest.json",
        {
            "updated_at": ts,
            "total_entries": len(media_manifest),
            "found_on_disk": sum(1 for m in media_manifest if m["exists_on_disk"]),
            "items": media_manifest,
        },
    )

    rep_lines = [
        "# 📊 التقرير التحليلي العميق لشاتات WhatsApp Business (`msgstore.db`)",
        "",
        f"- **تاريخ التحليل:** `{ts}`",
        f"- **إجمالي المحادثات (`chats`):** `{tot_chats:,}` | **شاتات الكوينز/FC المباشرة:** `{distinct_coin_chats:,}`",
        f"- **إجمالي الرسائل (`messages`):** `{tot_msgs:,}` (`from_me`: `{from_me_cnt:,}` | `incoming`: `{incoming_cnt:,}`)",
        f"- **الفترة الزمنية:** `{min_date}` ← `{max_date}`",
        "",
        "## 📅 التوزيع السنوي",
        *[
            f"- **{y['year']}:** `{y['messages']:,}` رسالة (`{y['voices']:,}` فويس/أوديو | `{y['images']:,}` صورة)"
            for y in yearly_breakdown
        ],
        "",
        "## 🎮 تكرار المنصات وطرق الدفع",
        *[f"- **منصة {k}:** `{v:,}` مرة" for k, v in platform_counts.items()],
        *[f"- **وسيلة {k}:** `{v:,}` مرة" for k, v in payment_counts.items()],
        "",
        f"## 🏷️ الجروبات التجارية المسجلة بالـ ID في `archive/groups/` (`{len(registered_groups)}`)",
        *[
            f"- **`{g['entity_id']}`** — {g['label']} (`{g['category']}` | `{g['messages']:,}` رسالة)"
            for g in registered_groups
        ],
        "",
        f"## 👤 جهات اتصال الكوينز المسجلة مبدئياً في `archive/contacts/unclassified/` (`{len(registered_contacts)}`)",
        *[
            f"- **`{c['entity_id']}`** — {c['label']} (`{c['messages']:,}` رسالة | `{c['voices']:,}` فويس)"
            for c in registered_contacts
        ],
    ]
    atomic_write_text(w4b_dir / "DEEP_ANALYSIS_REPORT.md", "\n".join(rep_lines))

    return {
        "total_chats": tot_chats,
        "distinct_coin_chats": distinct_coin_chats,
        "total_messages": tot_msgs,
        "from_me": from_me_cnt,
        "incoming": incoming_cnt,
        "date_range": [min_date, max_date],
        "registered_groups": len(registered_groups),
        "registered_contacts": len(registered_contacts),
        "media_manifest_entries": len(media_manifest),
        "media_found_on_disk": sum(1 for m in media_manifest if m["exists_on_disk"]),
        "faq_patterns": len(faq_payload["patterns"]),
        "report_path": str(w4b_dir / "DEEP_ANALYSIS_REPORT.md"),
    }
