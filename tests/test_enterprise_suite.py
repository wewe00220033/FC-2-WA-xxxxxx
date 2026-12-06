# -*- coding: utf-8 -*-
"""Comprehensive unit tests for DEC-021 enterprise modules (Dual Profiles, Anti-Fraud, Pricing Guard, GAN/HITL, OrderOps, Shards)."""

from __future__ import annotations

import json
import pathlib
import shutil
import sqlite3
import tempfile
import unittest

from unittest import mock  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]

from engines.archive_packer import build_cloud_vision_offload_plan, pack_chats_for_github  # noqa: E402
from engines.gan_trainer import (  # noqa: E402
    enqueue_hitl_item,
    evaluate_candidate_with_evidence,
    load_hitl_queue,
    record_hitl_decision,
    rerun_hitl_recheck,
    run_gan_self_play_session,
    verify_four_layers_with_self_review,
)
from engines.memory_compactor import init_memory_fts, upsert_chat_memory  # noqa: E402
from engines.order_ops import (  # noqa: E402
    advance_account_intake,
    audit_coin_drift,
    check_due_followups,
    evaluate_backup_codes_submission,
    get_order_audit_history,
    record_coin_snapshot,
    record_internal_withdrawal,
    register_order_intent,
)
from engines.pipeline_orchestrator import _open_pipeline_db  # noqa: E402
from engines.pricing_calculator import (  # noqa: E402
    calculate_payout,
    parse_coin_amount_millions,
    save_manual_pricing,
    update_vip_members,
)
from engines.profile_dual_store import (  # noqa: E402
    attempt_mutate_raw_profile,
    compare_profiles,
    ensure_immutable_raw_profile,
    get_smart_profile,
    investigate_identity_claim,
    rebuild_identity_index,
    record_customer_chat_profile,
    upsert_smart_profile,
)
from telegram_bot.simulator import generate_smart_reply  # noqa: E402
from telegram_bot.smart_sales_bot import run_telegram_bot  # noqa: E402


class TestEnterpriseSuite(unittest.TestCase):
    def _init_sandbox(self, td: str) -> pathlib.Path:
        sb = pathlib.Path(td)
        (sb / "config").mkdir(parents=True, exist_ok=True)
        (sb / "state").mkdir(parents=True, exist_ok=True)
        (sb / "archive" / "knowledge").mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "config" / "settings.json", sb / "config" / "settings.json")
        if (ROOT / "config" / "dialect_glossary.json").is_file():
            shutil.copy2(ROOT / "config" / "dialect_glossary.json", sb / "config" / "dialect_glossary.json")
        return sb

    def test_dual_profiles_immutability_comparison_and_anti_fraud_graph(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            sb = self._init_sandbox(td)
            raw_msgs = [
                {"msg_id": 1, "from_me": False, "timestamp": 1000, "text_data": "معايا 1M كوينز PS5 ورقمي التاني 01099887766"},
                {"msg_id": 2, "from_me": False, "timestamp": 1005, "text_data": "ايميلي old@example.com وناس بتقول جروب المقاطعة عامل قلق"},
            ]
            res1 = ensure_immutable_raw_profile(
                sb,
                profile_key="chat_10_a",
                chat_row_id=10,
                canonical_jid="201011223344@s.whatsapp.net",
                raw_messages=raw_msgs,
            )
            self.assertEqual(res1["action"], "created")
            lock_chk = attempt_mutate_raw_profile(sb, profile_key="chat_10_a")
            self.assertFalse(lock_chk["allowed"])
            self.assertEqual(lock_chk["reason"], "IMMUTABLE_RAW_FILE_1_LOCKED")

            # Re-invoking with extra message must preserve baseline_sha256 intact and append only
            res2 = ensure_immutable_raw_profile(
                sb,
                profile_key="chat_10_a",
                chat_row_id=10,
                canonical_jid="201011223344@s.whatsapp.net",
                raw_messages=[*raw_msgs, {"msg_id": 3, "from_me": True, "timestamp": 1010, "text_data": "﮼تمام ✅"}],
            )
            self.assertEqual(res2["action"], "appended_only")
            self.assertEqual(res2["baseline_sha256"], res1["baseline_sha256"])

            upsert_smart_profile(
                sb,
                profile_key="chat_10_a",
                updates={
                    "chat_row_id": 10,
                    "canonical_jid": "201011223344@s.whatsapp.net",
                    "phones": ["01011223344", "01099887766"],
                    "emails": ["old@example.com"],
                    "platforms": ["PS5"],
                    "whatsapp_nicknames": ["احمد PS"],
                    "risk_flags": ["boycott_signal"],
                    "role_classification": "boycott_suspect",
                },
            )
            upsert_smart_profile(
                sb,
                profile_key="chat_11_b",
                updates={
                    "chat_row_id": 11,
                    "canonical_jid": "201099887766@s.whatsapp.net",
                    "phones": ["01099887766"],
                    "platforms": ["PS5"],
                    "role_classification": "general",
                },
            )
            rebuild_identity_index(sb)
            cmp_res = compare_profiles(sb, "chat_10_a", "chat_11_b")
            self.assertTrue(cmp_res["same_owner_likely"])
            self.assertIn("01099887766", cmp_res["shared_phones"])

            inv = investigate_identity_claim(sb, text_claim="انا جاي من طرف صاحبي رقمه 01099887766")
            self.assertEqual(inv["verdict"], "high_risk_boycott_affiliation")
            self.assertIn("boycott_signal", inv["risk_flags"])

    def test_pricing_stop_guard_blocks_errors_and_calculates_valid_payout(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            sb = self._init_sandbox(td)
            # Reversed tier (large < mid) -> blocked by Stop Guard
            bad_rev = save_manual_pricing(
                sb,
                {
                    "merchant_sell_per_1m": 1000,
                    "tier_small_50k_to_under_500k": 800,
                    "tier_mid_500k_to_under_1m": 900,
                    "tier_large_1m_to_50m": 850,
                },
            )
            self.assertFalse(bad_rev["saved"])
            self.assertTrue(bad_rev["stop_alert"])

            # Typo +1000 spike on VIP -> blocked by Stop Guard
            bad_vip = save_manual_pricing(
                sb,
                {
                    "merchant_sell_per_1m": 1000,
                    "tier_small_50k_to_under_500k": 800,
                    "tier_mid_500k_to_under_1m": 900,
                    "tier_large_1m_to_50m": 950,
                    "vip": {"enabled": True, "price_per_1m": 1975},
                },
            )
            self.assertFalse(bad_vip["saved"])
            self.assertTrue(any("ستوب رقم غلط" in e for e in bad_vip["errors"]))

            # Margin < 25 -> blocked
            bad_margin = save_manual_pricing(
                sb,
                {
                    "merchant_sell_per_1m": 1000,
                    "tier_small_50k_to_under_500k": 800,
                    "tier_mid_500k_to_under_1m": 900,
                    "tier_large_1m_to_50m": 980,
                },
            )
            self.assertFalse(bad_margin["saved"])

            # Valid setup with VIP + fee extraction
            good = save_manual_pricing(
                sb,
                {
                    "merchant_sell_per_1m": 1000,
                    "tier_small_50k_to_under_500k": 800,
                    "tier_mid_500k_to_under_1m": 900,
                    "tier_large_1m_to_50m": 950,
                    "vip": {"enabled": True, "price_per_1m": 975},
                    "transfer_fees_pct": {"vodafone_cash": 1.0, "instapay": None},
                },
            )
            self.assertTrue(good["saved"])

            self.assertEqual(parse_coin_amount_millions("500K")["millions"], 0.5)
            q_vip = calculate_payout(sb, amount_input="2M", transfer_method="vodafone_cash", is_vip=True)
            self.assertTrue(q_vip["ok"])
            self.assertEqual(q_vip["tier_used"], "vip")
            self.assertEqual(q_vip["gross_amount"], 1950.0)
            self.assertEqual(q_vip["net_payout"], 1930.5)

            q_pending_fee = calculate_payout(sb, amount_input="500K", transfer_method="instapay")
            self.assertTrue(q_pending_fee["pending_provider_extraction"])
            self.assertEqual(q_pending_fee["gross_amount"], 450.0)
            self.assertIsNone(q_pending_fee["net_payout"])

            # Simulator asks for platform first when unknown on price_inquiry
            ask_blind = generate_smart_reply(sb, user_id=444, user_text="السعر كام النهارده؟", use_llm=False)
            self.assertIn("منصتك", ask_blind["reply"])

    def test_four_layer_gan_self_review_and_hitl_workflow(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            sb = self._init_sandbox(td)
            calls = {"l1": 0, "l2": 0, "l3": 0}

            def l1_fn(prompt: str) -> dict[str, object]:
                calls["l1"] += 1
                if "مراجعة ذاتية" in prompt:
                    return {"ok": True, "text": "وعليكم السلام ورحمة الله، نورتني مكانك #سنيورة_شهد 👑"}
                return {"ok": True, "text": "أنا ذكاء اصطناعي وأرد عليك"}  # fails persona first

            def l2_fn(prompt: str) -> dict[str, object]:
                calls["l2"] += 1
                return {"ok": True, "text": "أهلاً بك يا غالي مختلف تماماً"}

            def l3_fn(prompt: str) -> dict[str, object]:
                calls["l3"] += 1
                return {"ok": True, "text": "وعليكم السلام، نورتني في متجر السنيورة، تحت أمرك #سنيورة_شهد 👑"}

            res = verify_four_layers_with_self_review(
                sb,
                question="السلام عليكم",
                layer1_fn=l1_fn,
                layer2_fn=l2_fn,
                layer3_arbiter_fn=l3_fn,
            )
            self.assertTrue(res["ok"])
            self.assertTrue(res["trace"]["self_review_triggered"])
            self.assertEqual(calls["l1"], 2)  # Initial + 1 bounded self-review round
            self.assertTrue(res["hitl_review_id"].startswith("HITL-"))

            dec = record_hitl_decision(sb, review_id=res["hitl_review_id"], decision="صح", note="تمام")
            self.assertTrue(dec["ok"])
            self.assertEqual(dec["item"]["status"], "approved")
            q_data = load_hitl_queue(sb)
            self.assertEqual(len(q_data["items"]), 1)

            crit = evaluate_candidate_with_evidence(sb, question="السعر كام النهارده؟", candidate_reply="ب 950 جنيه", has_profile=False)
            self.assertFalse(crit["passed"])

            ses = run_gan_self_play_session(
                sb,
                prompts=["السلام عليكم"],
                layer1_fn=lambda p: {"ok": True, "text": "وعليكم السلام نورتني #سنيورة_شهد 👑"},
                layer2_fn=lambda p: {"ok": True, "text": "وعليكم السلام نورتني #سنيورة_شهد 👑"},
            )
            self.assertEqual(ses["passed"], 1)

    def test_order_ops_5m_timer_backup_codes_and_coin_drift_audit(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            sb = self._init_sandbox(td)
            t0 = 1_700_000_000.0
            reg = register_order_intent(sb, customer_id=777, transfer_speed="instant", followup_delay_sec=300, now_ts=t0)
            self.assertEqual(check_due_followups(sb, now_ts=t0 + 120), [])
            due = check_due_followups(sb, now_ts=t0 + 305)
            self.assertEqual(len(due), 1)
            self.assertIn("بعتت حاجة", due[0]["message"])

            s1 = advance_account_intake(sb, order_id=reg["order_id"], email="old@example.com")
            self.assertEqual(s1["state"], "need_password")
            s2 = advance_account_intake(sb, order_id=reg["order_id"], has_password=True)
            self.assertEqual(s2["state"], "need_codes")
            self.assertIn("https://", s2["reply"])

            bad_codes = evaluate_backup_codes_submission(
                sb,
                order_id=reg["order_id"],
                codes=[{"code": "11112222", "style": "gray_light", "used": True}],
                login_opened=False,
            )
            self.assertFalse(bad_codes["accepted"])

            good_codes = evaluate_backup_codes_submission(
                sb,
                order_id=reg["order_id"],
                codes=[{"code": "99887766", "style": "bold_dark", "used": False}],
                login_opened=True,
            )
            self.assertTrue(good_codes["accepted"])

            record_coin_snapshot(sb, order_id=reg["order_id"], coins_balance=1_000_000, is_initial=True)
            record_internal_withdrawal(sb, order_id=reg["order_id"], amount_withdrawn=0)
            drift = audit_coin_drift(sb, order_id=reg["order_id"], current_observed_balance=300_000)
            self.assertTrue(drift["drift_detected"])
            self.assertEqual(drift["missing_coins"], 700_000)

    def test_compact_shards_packer_and_cloud_vision_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            sb = self._init_sandbox(td)
            pipe_db = sb / "state" / "pipeline.db"
            con = _open_pipeline_db(pipe_db)
            try:
                init_memory_fts(con)
                con.execute(
                    "INSERT INTO chat_memories (seq_num, chat_row_id, canonical_jid, primary_topic, raw_count, compacted_count, noise_dropped, summary_text, ai_organized_json, updated_at) "
                    "VALUES (1, 10, '2010@s.whatsapp.net', 'coins_fc', 5, 3, 2, 'ملخص بيع مليون كوينز ب 950 جنيه', '{\"status\":\"done\"}', '2026-12-05')"
                )
                con.commit()
            finally:
                con.close()

            img_dir = sb / "extracted" / "w4b" / "Media" / "WhatsApp Images"
            img_dir.mkdir(parents=True, exist_ok=True)
            (img_dir / "IMG-1.jpg").write_bytes(b"\xff\xd8\xff\xe0" + b"0" * 1024)

            pack_res = pack_chats_for_github(sb, max_shard_mb=20.0)
            self.assertTrue(pack_res["ok"])
            self.assertEqual(pack_res["total_rows"], 1)
            self.assertEqual(len(pack_res["shards"]), 1)
            self.assertTrue((sb / pack_res["shards"][0]["file"]).is_file())

            plan = build_cloud_vision_offload_plan(sb)
            self.assertTrue(plan["ok"])
            self.assertEqual(plan["total_images_on_disk"], 1)
            self.assertEqual(plan["voice_execution"], "local_gemini_plus_silero_vad")

    def test_customer_persistent_ai_profile_and_cross_fts5_anti_fraud(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            sb = self._init_sandbox(td)
            # 1) Turn 1 creates File 1 Immutable Raw + File 2 Smart Profile automatically
            t1 = generate_smart_reply(sb, user_id=445, user_text="عايز ابيع 2M كوينز PS5 انستاباي", use_llm=False)
            self.assertEqual(t1["profile_summary"]["interactions_count"], 1)
            prof1 = get_smart_profile(sb, "tg_445")
            self.assertTrue(any("PS5" in p or "PlayStation" in p for p in prof1.get("platforms", [])))

            t2 = generate_smart_reply(sb, user_id=445, user_text="السعر كام النهارده؟", use_llm=False)
            self.assertEqual(t2["profile_summary"]["interactions_count"], 2)
            self.assertFalse((sb / "archive" / "profiles" / "raw" / "tg_445.json").exists())
            raw_doc = json.loads((sb / "state" / "live_profiles" / "raw" / "tg_445.json").read_text(encoding="utf-8"))
            self.assertEqual(len(raw_doc["immutable_raw"]["messages"]), 1)
            self.assertEqual(len(raw_doc["append_only_events"]), 1)

            # 2) Pre-existing File 2 Smart Profile hydrates new session without prior tg_conversations rows
            upsert_smart_profile(
                sb,
                profile_key="tg_446",
                updates={
                    "chat_row_id": 0,
                    "canonical_jid": "tg_446@telegram",
                    "platforms": ["Xbox"],
                    "payment_methods": ["Vodafone Cash"],
                    "interactions_count": 3,
                    "role_classification": "customer_seller",
                },
            )
            t_hyd = generate_smart_reply(sb, user_id=446, user_text="السعر كام النهارده؟", use_llm=False)
            self.assertEqual(t_hyd["slots"].get("platform"), "Xbox")
            self.assertNotIn("منصتك", t_hyd["reply"])
            self.assertEqual(t_hyd["profile_summary"]["interactions_count"], 4)

            # 3) Cross-FTS5 anti-fraud lookup across pipeline.db
            pipe_db = sb / "state" / "pipeline.db"
            con = _open_pipeline_db(pipe_db)
            try:
                upsert_chat_memory(
                    con,
                    seq_num=9,
                    chat_row_id=99,
                    canonical_jid="201055443322@s.whatsapp.net",
                    compacted={
                        "primary_topic": "coins_fc",
                        "raw_messages_count": 2,
                        "compacted_messages_count": 2,
                        "greeting_noise_dropped": 0,
                        "polished_compacted": "عميل بيتكلم عن حزب المقاطعة ورقمه التاني 01055443322",
                    },
                    root_path=sb,
                )
                con.commit()
            finally:
                con.close()
            fts_inv = investigate_identity_claim(sb, text_claim="رقمي التاني 01055443322")
            self.assertEqual(fts_inv["verdict"], "high_risk_boycott_affiliation")
            self.assertGreaterEqual(len(fts_inv["fts_matches"]), 1)

    def test_pricing_stop_guard_extended_rules_and_unit_note(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            sb = self._init_sandbox(td)
            self.assertFalse(save_manual_pricing(sb, {"merchant_sell_per_1m": 1000, "flat_mode": True, "tier_large_1m_to_50m": None})["saved"])
            self.assertFalse(save_manual_pricing(sb, {"merchant_sell_per_1m": 1000, "foreign_supplier_sell_per_1m": 0, "tier_large_1m_to_50m": 900})["saved"])
            self.assertFalse(
                save_manual_pricing(
                    sb,
                    {"merchant_sell_per_1m": 1000, "tier_large_1m_to_50m": 950, "vip": {"enabled": True, "price_per_1m": 950}},
                )["saved"]
            )
            self.assertFalse(
                save_manual_pricing(
                    sb,
                    {"merchant_sell_per_1m": 1000, "tier_large_1m_to_50m": 950, "transfer_fees_pct": {"vodafone_cash": 60.0}},
                )["saved"]
            )
            ok_p = save_manual_pricing(
                sb,
                {
                    "merchant_sell_per_1m": 1000,
                    "tier_small_50k_to_under_500k": 800,
                    "tier_mid_500k_to_under_1m": 900,
                    "tier_large_1m_to_50m": 950,
                    "transfer_fees_pct": {"vodafone_cash": 1.0},
                },
            )
            self.assertTrue(ok_p["saved"])
            q100 = calculate_payout(sb, amount_input="100K", transfer_method="vodafone_cash")
            self.assertTrue(q100["ok"])
            self.assertIn("unit_label_note", q100)

            vm = update_vip_members(sb, add_ids=["777001"], remove_ids=[])
            self.assertIn("777001", vm["member_ids"])
            vm2 = update_vip_members(sb, remove_ids=["777001"])
            self.assertNotIn("777001", vm2["member_ids"])

    def test_telegram_owner_set_pricing_calc_and_hitl_decide_flow(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            sb = self._init_sandbox(td)
            (sb / "config" / "local_paths.json").write_text(
                json.dumps({"telegram_bot": {"token": "000000000:TEST", "allowed_chat_id": 1124247595}}),
                encoding="utf-8",
            )
            item = enqueue_hitl_item(
                sb,
                question="السلام عليكم",
                proposed_reply="وعليكم السلام نورتني #سنيورة_شهد 👑",
                verification_trace={"resolution": "parallel_consensus_passed"},
            )
            rid = item["review_id"]

            sent: list[tuple[int, str]] = []
            batches = [
                {
                    "result": [
                        {"update_id": 1, "message": {"chat": {"id": 555555}, "text": "/set_pricing sell=1000 large=950"}},
                        {"update_id": 2, "message": {"chat": {"id": 1124247595}, "text": "/set_pricing sell=1000 mid=900 large=850"}},
                        {"update_id": 3, "message": {"chat": {"id": 1124247595}, "text": "/set_pricing sell=1000 small=800 mid=900 large=950 vip=975"}},
                        {"update_id": 4, "message": {"chat": {"id": 1124247595}, "text": "/calc 2M vip"}},
                        {"update_id": 5, "message": {"chat": {"id": 1124247595}, "text": f"/hitl {rid} صح ممتاز"}},
                    ]
                }
            ]

            class StopBot(BaseException):
                pass

            def fake_post(token: str, method: str, data: dict, timeout: int = 30):
                if method == "getUpdates":
                    if batches:
                        return batches.pop(0)
                    raise StopBot()
                if method == "sendMessage":
                    sent.append((int(data["chat_id"]), str(data["text"])))
                return {"ok": True}

            with mock.patch("telegram_bot.smart_sales_bot._tg_post", side_effect=fake_post):
                with self.assertRaises(StopBot):
                    run_telegram_bot(sb)

            self.assertEqual(len(sent), 5)
            self.assertIn("مخصص لمالك المتجر", sent[0][1])
            self.assertIn("ستوب رقم غلط", sent[1][1])
            self.assertIn("تم اعتماد وحفظ", sent[2][1])
            self.assertIn("الآلة الحاسبة", sent[3][1])
            self.assertIn("1950.0", sent[3][1])
            self.assertIn("approved", sent[4][1])

    def test_gan_critic_strict_greeting_paid_flag_and_hitl_recheck(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            sb = self._init_sandbox(td)
            # Greeting reply missing "وعليكم" must fail critic
            bad_greet = evaluate_candidate_with_evidence(
                sb,
                question="السلام عليكم",
                candidate_reply="نورتني مكانك #سنيورة_شهد 👑",
                has_profile=False,
            )
            self.assertFalse(bad_greet["passed"])
            self.assertTrue(any("MISSING_GREETING_MIRROR" in e for e in bad_greet["issues"]))

            # All free layers fail -> needs_paid_model=True
            esc = verify_four_layers_with_self_review(
                sb,
                question="السلام عليكم",
                layer1_fn=lambda p: {"ok": True, "text": "أنا ذكاء اصطناعي"},
                layer2_fn=lambda p: {"ok": True, "text": "أنا روبوت"},
                layer3_arbiter_fn=lambda p: {"ok": True, "text": "أنا بوت"},
                layer4_paid_fn=None,
            )
            self.assertFalse(esc["ok"])
            self.assertTrue(esc["trace"]["needs_paid_model"])

            # Mark HITL item for recheck with owner note and re-run cleanly
            parent_id = esc["hitl_review_id"]
            record_hitl_decision(sb, review_id=parent_id, decision="راجع تاني", note="رد ب وعليكم السلام")
            re_res = rerun_hitl_recheck(
                sb,
                review_id=parent_id,
                layer1_fn=lambda p: {"ok": True, "text": "وعليكم السلام ورحمة الله، نورتني مكانك #سنيورة_شهد 👑"},
                layer2_fn=lambda p: {"ok": True, "text": "وعليكم السلام نورتني #سنيورة_شهد 👑"},
            )
            self.assertTrue(re_res["ok"])
            self.assertEqual(re_res["parent_review_id"], parent_id)
            q_items = {it["review_id"]: it for it in load_hitl_queue(sb)["items"]}
            self.assertEqual(q_items[parent_id].get("recheck_child_id"), re_res["hitl_review_id"])

    def test_order_ops_max_followups_strict_codes_and_audit_history(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            sb = self._init_sandbox(td)
            t0 = 1_700_000_000.0
            reg = register_order_intent(sb, customer_id=888, followup_delay_sec=300, now_ts=t0)
            oid = reg["order_id"]

            d1 = check_due_followups(sb, now_ts=t0 + 305, max_followups=3)
            self.assertEqual(len(d1), 1)
            self.assertFalse(d1[0]["followup_exhausted"])
            d2 = check_due_followups(sb, now_ts=t0 + 610, max_followups=3)
            self.assertEqual(len(d2), 1)
            d3 = check_due_followups(sb, now_ts=t0 + 915, max_followups=3)
            self.assertEqual(len(d3), 1)
            self.assertTrue(d3[0]["followup_exhausted"])
            # 4th check must NOT spam
            self.assertEqual(check_due_followups(sb, now_ts=t0 + 1500, max_followups=3), [])

            # Partial (<6) fresh codes without confirmed login_opened=True must be rejected
            part = evaluate_backup_codes_submission(
                sb,
                order_id=oid,
                codes=[{"code": "11223344", "style": "bold_dark", "used": False}, {"code": "22334455", "style": "bold_dark", "used": False}],
                login_opened=None,
            )
            self.assertFalse(part["accepted"])

            # Snapshot + audit history check
            record_coin_snapshot(sb, order_id=oid, coins_balance=1_500_000, is_initial=True, note="intake check")
            audit_coin_drift(sb, order_id=oid, current_observed_balance=1_500_000)
            hist = get_order_audit_history(sb, order_id=oid)
            self.assertTrue(hist["ok"])
            self.assertGreaterEqual(len(hist["audit_log"]), 2)

    def test_live_qa_log_has_no_compaction_summary_leakage(self) -> None:
        qa_md = ROOT / "CONVERSATION_QA.md"
        if qa_md.is_file():
            txt = qa_md.read_text(encoding="utf-8")
            self.assertNotIn("<CONTEXT_SUMMARY>", txt)
            self.assertNotIn("RESUMING MY OWN TASK", txt)

    def test_dec025_privacy_pricing_persona_gan_and_live_bot_fixes(self) -> None:
        import os
        from engines.backfill_organizer import _query_pending_organizer_rows, backfill_completed_chats
        from engines.gan_trainer import _replies_agree
        from guards.integrity_guard import SECRET_RE
        from guards.persona_guard import evaluate_reply_persona, format_persona_prompt_block
        from guards.public_repo_sanitizer import active_live_bot_rules, sanitize_public_archive_files, sanitize_public_text

        with tempfile.TemporaryDirectory() as td:
            sb = self._init_sandbox(td)

            # 1) P0: National ID must NEVER leak 11-digit phones and duplicate NIDs must cross-match via hash
            p1 = record_customer_chat_profile(
                sb,
                user_id=9001,
                user_text="رقمي القومي 29901011234567 ومعايا كمان 29905052345678 عايز ابيع 1M",
            )
            p2 = record_customer_chat_profile(
                sb,
                user_id=9002,
                user_text="مساء الخير بطاقتي 29905052345678 ومعايا 500K",
            )
            self.assertEqual(p1["phones"], [])
            self.assertEqual(p2["phones"], [])
            self.assertEqual(len(p1.get("national_id_hashes") or []), 2)
            cmp_nid = compare_profiles(sb, "tg_9001", "tg_9002")
            self.assertTrue(cmp_nid["same_owner_likely"])
            self.assertEqual(len(cmp_nid["shared_national_id_hashes"]), 1)
            inv_nid = investigate_identity_claim(sb, text_claim="رقمي القومي 29905052345678")
            self.assertEqual(inv_nid["searched_phones"], [])
            self.assertEqual(inv_nid["verdict"], "review_cross_linked_identity")
            self.assertFalse((sb / "archive" / "profiles" / "raw" / "tg_9001.json").exists())
            raw_txt = (sb / "state" / "live_profiles" / "raw" / "tg_9001.json").read_text(encoding="utf-8")
            self.assertNotIn("29901011234567", raw_txt)
            self.assertNotIn("29905052345678", raw_txt)
            self.assertEqual(sanitize_public_archive_files(sb)["files_with_findings"], 0)

            # 2) P1: Pricing Stop-Guard edge cases + parser idioms + direction separation
            self.assertFalse(save_manual_pricing(sb, {"merchant_sell_per_1m": 1000})["saved"])
            self.assertFalse(save_manual_pricing(sb, {"merchant_sell_per_1m": 1000, "flat_mode": True, "tier_large_1m_to_50m": 950, "vip": {"enabled": True, "price_per_1m": 900}})["saved"])
            self.assertFalse(save_manual_pricing(sb, {"merchant_sell_per_1m": 1000, "tier_small_50k_to_under_500k": 80, "tier_large_1m_to_50m": 950})["saved"])
            self.assertTrue(save_manual_pricing(sb, {"merchant_sell_per_1m": 1000, "tier_small_50k_to_under_500k": 800, "tier_mid_500k_to_under_1m": 900, "tier_large_1m_to_50m": 950, "transfer_fees_pct": {"vodafone_cash": 1.0}})["saved"])
            self.assertFalse(calculate_payout(sb, amount_input="1M", transfer_method="paypal")["ok"])
            self.assertEqual(parse_coin_amount_millions("ربع مليون")["millions"], 0.25)
            self.assertEqual(parse_coin_amount_millions("مليون ونص")["millions"], 1.5)
            self.assertEqual(parse_coin_amount_millions("مليونين")["millions"], 2.0)

            # 3) P1: Simulator buy vs sell pricing direction + live LLM prompt grounding + likes/dislikes
            buy_res = generate_smart_reply(sb, user_id=9003, user_text="عايز اشتري 1M كوينز PS5 وبحب انستاباي وبكره التاخير", use_llm=False)
            self.assertEqual(buy_res["intent"], "buy_coins")
            self.assertEqual(buy_res["pricing_quote"]["rate_per_1m"], 1000.0)
            self.assertIn("انستاباي", buy_res["profile_summary"]["likes"])
            self.assertIn("التاخير", buy_res["profile_summary"]["dislikes"])

            captured_prompts: list[str] = []
            with mock.patch("engines.vision_router.VisionRouter.from_project") as m_vr:
                m_inst = m_vr.return_value
                m_inst.ask_text_with_failover.side_effect = lambda p, **kw: (captured_prompts.append(p) or {"ok": True, "provider": "doko", "text": "﮼تمام ✅ سعر المليون 1000 جنيه #سنيورة_شهد 👑"})
                live_res = generate_smart_reply(sb, user_id=9004, user_text="عايز اشتري 1M كوينز PS5", use_llm=True)
            self.assertTrue(captured_prompts and "1000.0" in captured_prompts[0])
            self.assertIsNotNone(live_res["pricing_quote"])

            # 4) P1: Persona whitespace + allowed phrase + GAN critic + number agreement + OrderOps guard
            cfg_s = json.loads((sb / "config" / "settings.json").read_text(encoding="utf-8"))
            self.assertFalse(evaluate_reply_persona("أنا ذكاء  اصطناعي", settings=cfg_s)["compliant"])
            self.assertIn("مساعد ذكي", format_persona_prompt_block(cfg_s))
            self.assertTrue(evaluate_candidate_with_evidence(sb, question="السعر كام النهارده؟", candidate_reply="قولي بس كونسول ولا كمبيوتر الأول #سنيورة_شهد 👑", has_profile=False)["passed"])
            self.assertFalse(_replies_agree("السعر 950 جنيه", "السعر 850 جنيه", True, True))
            self.assertFalse(evaluate_backup_codes_submission(sb, order_id="ORD-BOGUS", codes=[{"code": f"C{i}", "style": "bold_dark", "used": False} for i in range(6)])["accepted"])
            self.assertFalse(record_internal_withdrawal(sb, order_id="ORD-BOGUS", amount_withdrawn=100)["ok"])

            # 5) P1/P2: Live bot rules do NOT redact receipt amounts + github_pat_ + Backfill DRY RUN immutability
            live_clean, _ = sanitize_public_text("حولت 1500 جنيه رقم قومي 29901011234567", rules=active_live_bot_rules(sb))
            self.assertIn("1500 جنيه", live_clean)
            self.assertNotIn("29901011234567", live_clean)
            self.assertIsNotNone(SECRET_RE.search("github_pat_" + "a" * 22))

            pipe_db = sb / "state" / "pipeline.db"
            con = _open_pipeline_db(pipe_db)
            try:
                init_memory_fts(con)
                con.execute(
                    "INSERT INTO queue_chats (seq_num, queue_name, chat_row_id, canonical_jid_row_id, canonical_jid, merged_lids_json, first_ts, last_ts, messages_count, voices_count, images_count, status, updated_at) "
                    "VALUES (1, 'text_queue', 10, 10, '2010@s.whatsapp.net', '[]', 1000, 1010, 3, 0, 0, 'complete', '2026-12-05')"
                )
                con.execute("INSERT INTO chat_memories (seq_num, chat_row_id, canonical_jid, primary_topic, raw_count, compacted_count, noise_dropped, summary_text, ai_organized_json, updated_at) VALUES (1, 10, '2010@s.whatsapp.net', 'coins_fc', 3, 2, 1, 'ملخص', '{\"status\":\"done\"}', '2026-12-05')")
                con.commit()
                self.assertEqual(_query_pending_organizer_rows(con, limit=10, queues=("text_queue",)), [])
            finally:
                con.close()
            st_before = (os.stat(pipe_db).st_mtime_ns, os.stat(pipe_db).st_size)
            dry_res = backfill_completed_chats(sb, apply=False)
            st_after = (os.stat(pipe_db).st_mtime_ns, os.stat(pipe_db).st_size)
            self.assertTrue(dry_res["dry_run"])
            self.assertEqual(st_before, st_after)

            # 6) Telegram /calc invalid arg + /set_pricing fee_instapay + /hitl recheck wiring
            (sb / "config" / "local_paths.json").write_text(json.dumps({"telegram_bot": {"token": "000000000:TEST", "allowed_chat_id": 1124247595}}), encoding="utf-8")
            h_item = enqueue_hitl_item(sb, question="السلام عليكم", proposed_reply="أهلاً", verification_trace={"resolution": "x"})
            sent_tg: list[str] = []
            tg_batches = [{"result": [
                {"update_id": 1, "message": {"chat": {"id": 1124247595}, "text": "/set_pricing sell=1000 small=800 mid=900 large=950 fee_instapay=1.5"}},
                {"update_id": 2, "message": {"chat": {"id": 1124247595}, "text": "/calc 2M paypal"}},
                {"update_id": 3, "message": {"chat": {"id": 1124247595}, "text": f"/hitl {h_item['review_id']} راجع تاني"}},
            ]}]

            class StopTG(BaseException):
                pass

            def fake_tg(token: str, method: str, data: dict, timeout: int = 30):
                if method == "getUpdates":
                    if tg_batches:
                        return tg_batches.pop(0)
                    raise StopTG()
                if method == "sendMessage":
                    sent_tg.append(str(data["text"]))
                return {"ok": True}

            with mock.patch("telegram_bot.smart_sales_bot._tg_post", side_effect=fake_tg):
                with self.assertRaises(StopTG):
                    run_telegram_bot(sb)
            self.assertIn("معامل أو وسيلة دفع غير معروفة (paypal)", sent_tg[1])
            self.assertIn("إعادة المراجعة تلقائياً", sent_tg[2])

    def test_dec026_likes_md_recheck_fractions_llmlock_and_no_400_cap(self) -> None:
        from engines.gan_trainer import _replies_agree, verify_four_layers_with_self_review
        from engines.pipeline_orchestrator import _open_pipeline_db
        from engines.profile_dual_store import sync_dual_profiles_from_db
        from engines.tools_audit import run_tools_audit
        from guards.public_repo_sanitizer import sanitize_public_archive_files

        with tempfile.TemporaryDirectory() as td:
            sb = self._init_sandbox(td)

            # 1) National ID inside likes/dislikes + Arabic-Indic digits must NEVER leak to smart JSON or smart MD
            nid_pref = generate_smart_reply(
                sb,
                user_id=9101,
                user_text="بحب التحويل ببطاقة 29901011234567 ومعايا ٢٩٩٠٥٠٥٢٣٤٥٦٧٨ ومش بحب التاخير وبحب التعامل السريع",
                use_llm=False,
            )
            self.assertIn("التعامل السريع", nid_pref["profile_summary"]["likes"])
            self.assertNotIn("التاخير", nid_pref["profile_summary"]["likes"])
            self.assertIn("التاخير", nid_pref["profile_summary"]["dislikes"])
            self.assertFalse((sb / "archive" / "profiles" / "smart" / "tg_9101.md").exists())
            smart_md = (sb / "state" / "live_profiles" / "smart" / "tg_9101.md").read_text(encoding="utf-8")
            self.assertNotIn("29901011234567", smart_md)
            self.assertNotIn("٢٩٩٠٥٠٥٢٣٤٥٦٧٨", smart_md)
            self.assertEqual(sanitize_public_archive_files(sb)["files_with_findings"], 0)
            # Even if an archive smart MD gets polluted directly, sanitize_public_archive_files(apply=True) catches and cleans it
            upsert_smart_profile(sb, profile_key="chat_9101", updates={"whatsapp_nicknames": ["عميل تجريبي"]})
            chat_smart_path = sb / "archive" / "profiles" / "smart" / "chat_9101.md"
            chat_md = chat_smart_path.read_text(encoding="utf-8")
            chat_smart_path.write_text(chat_md + "\n29901011234567\n", encoding="utf-8")
            rem = sanitize_public_archive_files(sb, apply=True)
            self.assertGreaterEqual(rem["files_with_findings"], 1)
            self.assertNotIn("29901011234567", chat_smart_path.read_text(encoding="utf-8"))

            # 2) Post-LLM unpublished price invention blocker when use_llm=True
            with mock.patch("engines.vision_router.VisionRouter.from_project") as m_vr:
                m_vr.return_value.ask_text_with_failover.return_value = {
                    "ok": True,
                    "provider": "doko",
                    "text": "نورتني مكانك #سنيورة_شهد 👑 المليون النهارده بـ 950 جنيه!",
                }
                blocked_llm = generate_smart_reply(sb, user_id=9102, user_text="بكم المليون اليوم؟", use_llm=True)
            self.assertNotIn("950 جنيه", blocked_llm["reply"])

            # 3) Egyptian fractions + Telda other_wallets + ambiguous price_inquiry dual quote + fee_paypal rejection
            self.assertEqual(parse_coin_amount_millions("3 مليون وربع")["millions"], 3.25)
            self.assertEqual(parse_coin_amount_millions("1,5M")["millions"], 1.5)
            self.assertFalse(
                save_manual_pricing(
                    sb,
                    {
                        "merchant_sell_per_1m": 1000,
                        "tier_small_50k_to_under_500k": 800,
                        "tier_mid_500k_to_under_1m": 900,
                        "tier_large_1m_to_50m": 950,
                        "transfer_fees_pct": {"paypal": 99.0},
                    },
                )["saved"]
            )
            self.assertTrue(
                save_manual_pricing(
                    sb,
                    {
                        "merchant_sell_per_1m": 1000,
                        "tier_small_50k_to_under_500k": 800,
                        "tier_mid_500k_to_under_1m": 900,
                        "tier_large_1m_to_50m": 950,
                        "transfer_fees_pct": {"vodafone_cash": 1.0, "other_wallets": 2.0},
                    },
                )["saved"]
            )
            telda_res = generate_smart_reply(sb, user_id=9103, user_text="هبيعلك مليون ونص كوينز PS5 تيلدا", use_llm=False)
            self.assertEqual(telda_res["slots"]["amount"], "1.5M")
            self.assertEqual(telda_res["pricing_quote"]["transfer_method"], "other_wallets")
            dual_q = generate_smart_reply(sb, user_id=9104, user_text="كم اسعار 1M اليوم؟", use_llm=False)
            self.assertEqual(dual_q["intent"], "price_inquiry")
            self.assertEqual(dual_q["pricing_quote"]["direction"], "both")

            # 4) Withdrawal reassurance & GAN number agreement + FTS5 punctuation safety + HITL recheck non-empty reply
            reassure = generate_smart_reply(sb, user_id=9105, user_text="عامل ايه يا صديقي خلصتوا السحب ولا لسه؟", use_llm=False)
            self.assertEqual(reassure["intent"], "order_reassurance")
            self.assertIn("حاضر", reassure["reply"])
            self.assertTrue(_replies_agree("السعر 1,000 جنيه", "السعر ١٠٠٠ جنيه", True, True))

            pipe_db = sb / "state" / "pipeline.db"
            pcon = _open_pipeline_db(pipe_db)
            try:
                init_memory_fts(pcon)
                pcon.execute(
                    "INSERT INTO queue_chats (seq_num, queue_name, chat_row_id, canonical_jid_row_id, canonical_jid, merged_lids_json, first_ts, last_ts, messages_count, voices_count, images_count, status, updated_at) "
                    "VALUES (7, 'text_queue', 77, 77, '201077777777@s.whatsapp.net', '[]', 1000, 1010, 450, 0, 0, 'complete', '2026-12-05')"
                )
                pcon.execute(
                    "INSERT INTO chat_memories (seq_num, chat_row_id, canonical_jid, primary_topic, raw_count, compacted_count, noise_dropped, summary_text, ai_organized_json, updated_at) "
                    "VALUES (7, 77, '201077777777@s.whatsapp.net', 'coins_fc', 450, 450, 0, 'ملخص شات طويل', '{\"status\":\"done\"}', '2026-12-05')"
                )
                pcon.commit()
            finally:
                pcon.close()
            msg_db = sb / "extracted" / "w4b" / "decrypted" / "msgstore.db"
            msg_db.parent.mkdir(parents=True, exist_ok=True)
            mcon = sqlite3.connect(str(msg_db))
            try:
                mcon.execute("CREATE TABLE chat (_id INTEGER PRIMARY KEY, subject TEXT)")
                mcon.execute("CREATE TABLE message (_id INTEGER PRIMARY KEY, chat_row_id INTEGER, from_me INTEGER, timestamp INTEGER, text_data TEXT)")
                mcon.execute("INSERT INTO chat VALUES (77, 'عميل قديم PS5')")
                mcon.executemany(
                    "INSERT INTO message VALUES (?, 77, 0, ?, ?)",
                    [(i, 1730000000000 + i, f"رسالة رقم {i}") for i in range(1, 451)],
                )
                mcon.commit()
            finally:
                mcon.close()
            sync_dual_profiles_from_db(sb, limit=10)
            raw_450 = json.loads((sb / "archive" / "profiles" / "raw" / "chat_77_201077777777.json").read_text(encoding="utf-8"))
            self.assertEqual(len(raw_450["immutable_raw"]["messages"]), 450)

            fts_safe = verify_four_layers_with_self_review(
                sb,
                question="السعر كام النهارده؟ / PS5",
                layer1_fn=lambda q: {"ok": True, "text": "قولي بس كونسول ولا كمبيوتر الأول #سنيورة_شهد 👑"},
                layer2_fn=lambda q: {"ok": True, "text": "قولي بس كونسول ولا كمبيوتر الأول #سنيورة_شهد 👑"},
            )
            self.assertEqual(fts_safe["trace"]["fts_status"], "ok")

            (sb / "config" / "local_paths.json").write_text(json.dumps({"telegram_bot": {"token": "000000000:TEST", "allowed_chat_id": 1124247595}}), encoding="utf-8")
            h_item = enqueue_hitl_item(sb, question="السلام عليكم", proposed_reply="أهلاً", verification_trace={"resolution": "x"})
            sent_tg2: list[str] = []
            tg_batches2 = [{"result": [
                {"update_id": 10, "message": {"chat": {"id": 1124247595}, "text": "/set_pricing sell=1000 large=950 fee_paypal=2"}},
                {"update_id": 11, "message": {"chat": {"id": 1124247595}, "text": f"/hitl {h_item['review_id']} راجع تاني حسن الترحيب"}},
            ]}]

            class StopTG2(BaseException):
                pass

            def fake_tg2(token: str, method: str, data: dict, timeout: int = 30):
                if method == "getUpdates":
                    if tg_batches2:
                        return tg_batches2.pop(0)
                    raise StopTG2()
                if method == "sendMessage":
                    sent_tg2.append(str(data["text"]))
                return {"ok": True}

            with mock.patch("telegram_bot.smart_sales_bot._tg_post", side_effect=fake_tg2):
                with self.assertRaises(StopTG2):
                    run_telegram_bot(sb)
            self.assertIn("غير معروفة", sent_tg2[0])
            hq = load_hitl_queue(sb)["items"]
            parent_item = next(x for x in hq if x["review_id"] == h_item["review_id"])
            child_item = next(x for x in hq if x["review_id"] == parent_item["recheck_child_id"])
            self.assertTrue(bool(child_item["proposed_reply"].strip()))

            # 5) tools-audit --sync must NOT swallow inline prose mentioning TOOLS_AUDIT_AUTO_START
            (sb / "TOOLS_AUDIT_AND_TARGETS.md").write_text(
                "# Doc\n\nشرح مهم جداً يشير إلى `<!-- TOOLS_AUDIT_AUTO_START -->` داخل النص.\n\n<!-- TOOLS_AUDIT_AUTO_START -->\nقديم\n<!-- TOOLS_AUDIT_AUTO_END -->\n",
                encoding="utf-8",
            )
            from shutil import copy2
            copy2(ROOT / "state" / "tools_catalog.json", sb / "state" / "tools_catalog.json")
            run_tools_audit(sb, sync=True)
            doc_after = (sb / "TOOLS_AUDIT_AND_TARGETS.md").read_text(encoding="utf-8")
            self.assertIn("شرح مهم جداً يشير إلى", doc_after)

    def test_t27_00_slot_override_llm_guard_glossary_nid_pagination_and_persona(self) -> None:
        from engines.pipeline_orchestrator import _open_pipeline_db, init_memory_fts
        from engines.pricing_calculator import parse_coin_amount_millions, save_manual_pricing
        from engines.profile_dual_store import _hash_national_id, _strip_hard_secrets, sync_dual_profiles_from_db
        from guards.persona_guard import evaluate_reply_persona
        from guards.public_repo_sanitizer import sanitize_public_archive_files, sanitize_public_text
        from telegram_bot.simulator import _llm_reply_respects_pricing, generate_smart_reply

        with tempfile.TemporaryDirectory() as td:
            sb = self._init_sandbox(td)

            # 1) Live dialect_glossary.json MUST drive parser & simulator without code edits
            g_path = sb / "config" / "dialect_glossary.json"
            g_doc = json.loads(g_path.read_text(encoding="utf-8"))
            g_doc["coin_fraction_aliases"]["exact_millions"]["مليونين وتلت"] = 2.333
            g_doc["question_aliases"]["price_inquiry_tokens"].append("بقد ايه")
            g_path.write_text(json.dumps(g_doc, ensure_ascii=False, indent=2), encoding="utf-8")
            self.assertEqual(parse_coin_amount_millions("عايز مليونين وتلت كوينز", root=sb)["millions"], 2.333)
            self.assertEqual(parse_coin_amount_millions("3 مليون و ربع", root=sb)["millions"], 3.25)
            self.assertEqual(parse_coin_amount_millions("كنت عايز 2M بس خلاص خليها مليون بس", root=sb, prefer_latest=True)["label"], "1M")
            dyn_q = generate_smart_reply(sb, user_id=9201, user_text="بقد ايه الكوينز النهارده؟", use_llm=False)
            self.assertEqual(dyn_q["intent"], "price_inquiry")

            # 2) Multi-turn & same-turn slot override (newest beats oldest, trade direction preserved, unsupported payment rejected explicitly even with use_llm=True)
            self.assertTrue(
                save_manual_pricing(
                    sb,
                    {
                        "merchant_sell_per_1m": 1000,
                        "tier_small_50k_to_under_500k": 800,
                        "tier_mid_500k_to_under_1m": 900,
                        "tier_large_1m_to_50m": 950,
                        "vip": {"enabled": True, "price_per_1m": 975},
                        "transfer_fees_pct": {"vodafone_cash": 1.0, "other_wallets": 2.0, "instapay": 0.0},
                    },
                )["saved"]
            )
            generate_smart_reply(sb, user_id=9202, user_text="عايز أبيع 2M كوينز PS5 تيلدا", use_llm=False)
            turn2 = generate_smart_reply(sb, user_id=9202, user_text="خليها 1M بدل كده وخليها انستاباي", use_llm=False)
            self.assertEqual(turn2["intent"], "sell_coins")
            self.assertEqual(turn2["slots"]["amount"], "1M")
            self.assertEqual(turn2["slots"]["payment_method"], "InstaPay")
            self.assertEqual(turn2["pricing_quote"]["gross_amount"], 950.0)
            turn3_dir = generate_smart_reply(sb, user_id=9202, user_text="خليها 3M كوينز", use_llm=False)
            self.assertEqual(turn3_dir["intent"], "sell_coins")
            self.assertEqual(turn3_dir["pricing_quote"]["direction"], "sell_to_merchant")
            self.assertEqual(turn3_dir["pricing_quote"]["gross_amount"], 2850.0)
            unsup_res = generate_smart_reply(sb, user_id=9203, user_text="عايز أبيع 2M PS5 باي بال", use_llm=False)
            self.assertIn("PayPal", unsup_res["reply"])
            self.assertIsNone(unsup_res["pricing_quote"])
            with mock.patch("engines.vision_router.VisionRouter.from_project") as m_vr_pp:
                m_vr_pp.return_value.ask_text_with_failover.return_value = {"ok": True, "provider": "doko", "text": "تمام نحولك PayPal فوراً"}
                unsup_space = generate_smart_reply(sb, user_id=9203, user_text="عايز أبيع 2M PS5 pay pal", use_llm=True)
            self.assertIn("غير متاحة", unsup_space["reply"])
            self.assertIsNone(unsup_space["pricing_quote"])

            # 3) Post-LLM pricing guardrail closes ALL bypasses (unpublished 950ج, price_inquiry, mixed unprefixed numbers, wrong tier/direction, discount %, EA tax 5%)
            self.assertFalse(_llm_reply_respects_pricing("العامل النهارده 950 ج فوري", pricing_published=False, pricing_quote=None, intent="price_inquiry")[0])
            sample_quote = {"ok": True, "direction": "both", "rate_per_1m": 1000.0, "gross_amount": 1000.0}
            self.assertFalse(_llm_reply_respects_pricing("سعر المليون 300 جنيه", pricing_published=True, pricing_quote=sample_quote, intent="price_inquiry")[0])
            sell_q = {"ok": True, "direction": "sell_to_merchant", "rate_per_1m": 950.0, "gross_amount": 950.0, "fee_pct": 1.0, "net_payout": 940.5}
            buy_q = {"ok": True, "direction": "buy_from_merchant", "rate_per_1m": 1000.0, "gross_amount": 1000.0}
            pub_cfg = {"published": True, "rates_per_1m": {"merchant_sell_per_1m": 1000, "tier_small_50k_to_under_500k": 800, "tier_large_1m_to_50m": 950, "vip": {"enabled": True, "price_per_1m": 975}}}
            self.assertFalse(_llm_reply_respects_pricing("السعر 950 جنيه بس ليك عرض 400 جنيه", pricing_published=True, pricing_quote=sell_q, intent="sell_coins", pricing_cfg=pub_cfg)[0])
            self.assertFalse(_llm_reply_respects_pricing("السعر 950 جنيه بس 400", pricing_published=True, pricing_quote=sell_q, intent="sell_coins", pricing_cfg=pub_cfg)[0])
            self.assertFalse(_llm_reply_respects_pricing("سعر المليون 1000 بس لو عايز بسرعة 950", pricing_published=True, pricing_quote=buy_q, intent="buy_coins", pricing_cfg=pub_cfg)[0])
            self.assertFalse(_llm_reply_respects_pricing("سعر المليون 800 جنيه", pricing_published=True, pricing_quote=buy_q, intent="buy_coins", pricing_cfg=pub_cfg)[0])
            self.assertFalse(_llm_reply_respects_pricing("هشتري منك المليون بـ 1000 جنيه صافي", pricing_published=True, pricing_quote=sell_q, intent="sell_coins", pricing_cfg=pub_cfg)[0])
            self.assertFalse(_llm_reply_respects_pricing("سعر المليون 975 جنيه", pricing_published=True, pricing_quote=sell_q, intent="sell_coins", pricing_cfg=pub_cfg)[0])
            self.assertFalse(_llm_reply_respects_pricing("سعر المليون 1200", pricing_published=True, pricing_quote=sell_q, intent="sell_coins", pricing_cfg=pub_cfg)[0])
            self.assertFalse(_llm_reply_respects_pricing("هديك خصم خاص 5%", pricing_published=True, pricing_quote=sell_q, intent="sell_coins", pricing_cfg=pub_cfg)[0])
            self.assertFalse(_llm_reply_respects_pricing("هديك خصم خاص 10%", pricing_published=True, pricing_quote=sell_q, intent="sell_coins", pricing_cfg=pub_cfg)[0])
            self.assertTrue(_llm_reply_respects_pricing("خصم 5% ضريبة EA", pricing_published=True, pricing_quote=sell_q, intent="sell_coins", pricing_cfg=pub_cfg)[0])
            self.assertTrue(_llm_reply_respects_pricing("بعد خصم التحويل 1%", pricing_published=True, pricing_quote=sell_q, intent="sell_coins", pricing_cfg=pub_cfg)[0])
            self.assertFalse(_llm_reply_respects_pricing("السعر 5000 جنيه!", pricing_published=True, pricing_quote=None, intent="price_inquiry", pricing_cfg=pub_cfg)[0])

            # 4) All Egyptian NID split/masked/BiDi/Persian formats scrubbed & auto privacy_salt HMAC differs across workspaces
            for nid_sample in ("2990505 2345678", "2990 1011 234567", "29901011-234567", "2990.1011.234567", "29901011/234567", "2990505\u200f2345678", "٢٩٩٠٥٠٥ ٢٣٤٥٦٧٨", "۲۹۹۰۵۰۵ ۲۳۴۵۶۷۸"):
                clean_s, _ = sanitize_public_text(f"رقمي {nid_sample}", rules={"national_id"})
                self.assertEqual(clean_s, "رقمي [REDACTED_NATIONAL_ID]", f"Failed NID scrub on: {nid_sample!r}")
                self.assertEqual(_strip_hard_secrets(f"رقمي {nid_sample}"), "رقمي [REDACTED_NATIONAL_ID]")
            h_sb_a = _hash_national_id("2990505 2345678", sb)
            h_sb_b = _hash_national_id("٢٩٩٠٥٠٥٢٣٤٥٦٧٨", sb)
            self.assertEqual(h_sb_a, h_sb_b)
            self.assertTrue((sb / "config" / "local_paths.json").is_file())
            self.assertTrue(bool(json.loads((sb / "config" / "local_paths.json").read_text(encoding="utf-8")).get("privacy_salt")))
            with tempfile.TemporaryDirectory() as td_other:
                sb_other = pathlib.Path(td_other)
                h_other = _hash_national_id("2990505 2345678", sb_other)
                self.assertNotEqual(h_sb_a, h_other)
            phone_keep, _ = sanitize_public_text("رقمي 01012345678", rules={"national_id"})
            self.assertIn("01012345678", phone_keep)

            likes_pii = generate_smart_reply(sb, user_id=9204, user_text="بحب انستاباي على test@example.com و 01099887766 بطاقة 2990.1011.234567 و 2990505\u200b2345678", use_llm=False)
            self.assertNotIn("test@example.com", " ".join(likes_pii["profile_summary"]["likes"]))
            self.assertNotIn("01099887766", " ".join(likes_pii["profile_summary"]["likes"]))
            self.assertFalse((sb / "archive" / "profiles" / "raw" / "tg_9204.json").exists())
            raw_masked_txt = (sb / "state" / "live_profiles" / "raw" / "tg_9204.json").read_text(encoding="utf-8")
            self.assertNotIn("2990.1011.234567", raw_masked_txt)
            self.assertNotIn("2990505\u200b2345678", raw_masked_txt)
            self.assertEqual(sanitize_public_archive_files(sb)["files_with_findings"], 0)

            # 5) Spaced/tatweel/abbreviation bypasses caught by persona_guard
            cfg_s = json.loads((sb / "config" / "settings.json").read_text(encoding="utf-8"))
            for bad_p in ("انا ر و ب و ت المتجر", "انا بـ وت", "As A.I helper", "I am a i bot", "I am R.O.B.O.T", "بووت", "برنامج كمبيوتر", "نظام آلي", "موديل LLM", "أنا GPT", "I am a chatbot", "موديل لغوي"):
                self.assertFalse(evaluate_reply_persona(bad_p, settings=cfg_s)["compliant"], f"Missed persona violation: {bad_p}")

            # 6) Conversation-level pagination & BOTH list and dict forms of merged_lids_json
            pipe_db = sb / "state" / "pipeline.db"
            pcon = _open_pipeline_db(pipe_db)
            try:
                init_memory_fts(pcon)
                pcon.execute(
                    "INSERT INTO queue_chats (seq_num, queue_name, chat_row_id, canonical_jid_row_id, canonical_jid, merged_lids_json, first_ts, last_ts, messages_count, voices_count, images_count, status, updated_at) "
                    "VALUES (10, 'text_queue', 101, 101, '201011111111@s.whatsapp.net', '{\"chat_row_ids\": [101, 102], \"merged_lids\": [\"998877@lid\"]}', 1000, 1010, 2, 0, 0, 'complete', '2026-12-05'), "
                    "(20, 'text_queue', 103, 103, '201022222222@s.whatsapp.net', '[]', 1000, 1010, 1, 0, 0, 'complete', '2026-12-05')"
                )
                pcon.execute(
                    "INSERT INTO chat_memories (seq_num, chat_row_id, canonical_jid, primary_topic, raw_count, compacted_count, noise_dropped, summary_text, ai_organized_json, updated_at) "
                    "VALUES (10, 101, '201011111111@s.whatsapp.net', 'coins_fc', 2, 2, 0, 'ملخص 1', '{\"status\":\"done\"}', '2026-12-05'), "
                    "(20, 103, '201022222222@s.whatsapp.net', 'coins_fc', 1, 1, 0, 'ملخص 2', '{\"status\":\"done\"}', '2026-12-05')"
                )
                pcon.commit()
            finally:
                pcon.close()
            msg_db = sb / "extracted" / "w4b" / "decrypted" / "msgstore.db"
            msg_db.parent.mkdir(parents=True, exist_ok=True)
            mcon = sqlite3.connect(str(msg_db))
            try:
                mcon.execute("CREATE TABLE chat (_id INTEGER PRIMARY KEY, subject TEXT)")
                mcon.execute("CREATE TABLE message (_id INTEGER PRIMARY KEY, chat_row_id INTEGER, from_me INTEGER, timestamp INTEGER, text_data TEXT)")
                mcon.execute("INSERT INTO chat VALUES (101, 'عميل مدمج'), (102, NULL), (103, 'عميل ثاني')")
                mcon.execute("INSERT INTO message VALUES (1, 101, 0, 1730000001000, 'رسالة أساسية'), (2, 102, 0, 1730000002000, 'رسالة من ليد مدمج'), (3, 103, 0, 1730000003000, 'السلام عليكم')")
                mcon.commit()
            finally:
                mcon.close()
            page1 = sync_dual_profiles_from_db(sb, limit=1, start_seq_after=0, sync_all=False)
            self.assertEqual(page1["synced"], 1)
            self.assertTrue(page1["has_more"])
            self.assertEqual(page1["next_seq_cursor"], 10)
            raw_merged = json.loads((sb / "archive" / "profiles" / "raw" / "chat_101_201011111111.json").read_text(encoding="utf-8"))
            self.assertEqual(len(raw_merged["immutable_raw"]["messages"]), 2)
            page_rest = sync_dual_profiles_from_db(sb, limit=1, start_seq_after=page1["next_seq_cursor"], sync_all=True)
            self.assertEqual(page_rest["synced"], 1)
            self.assertFalse(page_rest["has_more"])

            # 7) Telegram /calc Telda/كاش/pay pal + idempotent double HITL recheck + nickname PII scrub
            from engines.gan_trainer import enqueue_hitl_item, load_hitl_queue, record_hitl_decision, rerun_hitl_recheck
            from engines.profile_dual_store import upsert_smart_profile
            from telegram_bot.smart_sales_bot import run_telegram_bot

            nick_p = upsert_smart_profile(sb, profile_key="tg_nick", updates={"whatsapp_nicknames": ["احمد 01012345678"]})
            self.assertNotIn("01012345678", " ".join(nick_p["whatsapp_nicknames"]))

            (sb / "config" / "local_paths.json").write_text(json.dumps({"telegram_bot": {"token": "000000000:TEST", "allowed_chat_id": 1124247595}}), encoding="utf-8")
            h_idem = enqueue_hitl_item(sb, question="السلام عليكم", proposed_reply="أهلاً", verification_trace={"resolution": "x"})
            record_hitl_decision(sb, review_id=h_idem["review_id"], decision="راجع تاني", note="حسن الترحيب")
            r1 = rerun_hitl_recheck(sb, review_id=h_idem["review_id"])
            r2 = rerun_hitl_recheck(sb, review_id=h_idem["review_id"])
            self.assertFalse(r1.get("idempotent_reused"))
            self.assertTrue(r2.get("idempotent_reused"))
            self.assertEqual(r1["hitl_review_id"], r2["hitl_review_id"])

            calc_msgs: list[str] = []
            calc_batches = [{"result": [
                {"update_id": 100, "message": {"chat": {"id": 1124247595}, "text": "/calc 2M Telda"}},
                {"update_id": 101, "message": {"chat": {"id": 1124247595}, "text": "/calc 2M كاش"}},
                {"update_id": 102, "message": {"chat": {"id": 1124247595}, "text": "/calc 2M pay pal"}},
            ]}]

            class StopTG3(BaseException):
                pass

            def fake_tg3(token: str, method: str, data: dict, timeout: int = 30):
                if method == "getUpdates":
                    if calc_batches:
                        return calc_batches.pop(0)
                    raise StopTG3()
                if method == "sendMessage":
                    calc_msgs.append(str(data["text"]))
                return {"ok": True}

            with mock.patch("telegram_bot.smart_sales_bot._tg_post", side_effect=fake_tg3):
                with self.assertRaises(StopTG3):
                    run_telegram_bot(sb)
            self.assertIn("other_wallets", calc_msgs[0])
            self.assertIn("vodafone_cash", calc_msgs[1])
            self.assertIn("غير معروفة", calc_msgs[2])

    def test_t27_00c_egm_cold_audit_hardening(self):
        from engines.bot_brain_builder import BASE_SCENARIOS, rebuild_bot_brain
        from engines.net_meter import get_network_usage_summary, record_network_usage
        from engines.pricing_calculator import _pricing_runtime_path, load_pricing_config
        from engines.vision_router import VisionRouter
        from guards.integrity_guard import validate_public_repo_ready
        from guards.persona_guard import (
            is_provider_persona_allowed,
            record_provider_persona_outcome,
            reset_provider_persona_status,
        )
        from guards.public_repo_sanitizer import (
            sanitize_public_archive_files,
            sanitize_public_text,
            scrub_national_ids_and_secrets,
        )
        from telegram_bot.simulator import _llm_reply_respects_pricing

        with tempfile.TemporaryDirectory() as td:
            sb = self._init_sandbox(td)
            shutil.copy2(ROOT / "config" / "pricing_live.json", sb / "config" / "pricing_live.json")
            shutil.copy2(ROOT / ".gitignore", sb / ".gitignore")
            (sb / "archive" / "knowledge" / "business_menu_schema.json").write_text("{}", encoding="utf-8")

            # 1) Runtime pricing isolated in state/pricing_live.json + root=root dialect glossary fix
            self.assertFalse(load_pricing_config(sb).get("published"))
            save_res = save_manual_pricing(
                sb,
                {
                    "merchant_sell_per_1m": 1000.0,
                    "tier_small_50k_to_under_500k": 800.0,
                    "tier_mid_500k_to_under_1m": 900.0,
                    "tier_large_1m_to_50m": 950.0,
                },
            )
            self.assertTrue(save_res.get("saved"))
            tracked_pricing = json.loads((sb / "config" / "pricing_live.json").read_text(encoding="utf-8"))
            self.assertFalse(tracked_pricing.get("published"))
            runtime_pricing = json.loads(_pricing_runtime_path(sb).read_text(encoding="utf-8"))
            self.assertTrue(runtime_pricing.get("published"))

            gl_path = sb / "config" / "dialect_glossary.json"
            gl_data = json.loads(gl_path.read_text(encoding="utf-8"))
            gl_data.setdefault("coin_fraction_aliases", {}).setdefault("exact_millions", {})["تيست_تريبل"] = 3.0
            gl_path.write_text(json.dumps(gl_data, ensure_ascii=False, indent=2), encoding="utf-8")
            calc_custom = calculate_payout(sb, amount_input="تيست_تريبل", direction="sell_to_merchant")
            self.assertTrue(calc_custom.get("ok"))
            self.assertEqual(calc_custom.get("millions"), 3.0)

            # 2) Tampered baseline fails closed + live tg_* goes to state/live_profiles + O(1) SQLite identity index
            res_init = ensure_immutable_raw_profile(
                sb,
                profile_key="chat_77",
                chat_row_id=77,
                canonical_jid="201001112233@s.whatsapp.net",
                raw_messages=[{"msg_id": 1, "timestamp": 1700000000, "from_me": 0, "text": "hello"}],
            )
            self.assertEqual(res_init.get("action"), "created")
            raw_p = sb / "archive" / "profiles" / "raw" / "chat_77.json"
            tampered_doc = json.loads(raw_p.read_text(encoding="utf-8"))
            tampered_doc["immutable_raw"]["messages"][0]["text"] = "tampered"
            raw_p.write_text(json.dumps(tampered_doc, ensure_ascii=False, indent=2), encoding="utf-8")
            res_blocked = ensure_immutable_raw_profile(
                sb,
                profile_key="chat_77",
                chat_row_id=77,
                canonical_jid="201001112233@s.whatsapp.net",
                raw_messages=[{"msg_id": 2, "timestamp": 1700000010, "from_me": 0, "text": "next"}],
            )
            self.assertFalse(res_blocked.get("allowed"))
            self.assertEqual(res_blocked.get("action"), "blocked_tampered_baseline")

            with mock.patch("engines.profile_dual_store.rebuild_identity_index", side_effect=AssertionError("must be O(1)")):
                record_customer_chat_profile(
                    sb,
                    user_id=55501,
                    user_text="حسابي test55@example.com",
                    slots={},
                )
            self.assertTrue((sb / "state" / "live_profiles" / "raw" / "tg_55501.json").is_file())
            self.assertFalse((sb / "archive" / "profiles" / "raw" / "tg_55501.json").exists())
            self.assertTrue((sb / "state" / "identity_index.db").is_file())

            # integrity_guard flags leaked tg_* under archive/profiles/ and published config Template
            (sb / "archive" / "profiles" / "raw" / "tg_999.json").write_text("{}", encoding="utf-8")
            (sb / "config" / "pricing_live.json").write_text(json.dumps({"published": True}), encoding="utf-8")
            ig_res = validate_public_repo_ready(sb)
            errs_joined = "\n".join(ig_res.get("errors") or [])
            self.assertIn("Live Telegram profile leaked into public archive", errs_joined)
            self.assertIn("Tracked config/pricing_live.json has published=true", errs_joined)
            (sb / "archive" / "profiles" / "raw" / "tg_999.json").unlink()
            shutil.copy2(ROOT / "config" / "pricing_live.json", sb / "config" / "pricing_live.json")

            # 3) Sanitizer T27-00c coverage: dict keys, pc price, brackets/citations, dotted/Tatweel NID
            sample = (
                "FC 24: Ultimate Edition - 1950 | PRIM Account (PS5) | 1075 "
                "من 2700 لي 2800 و220 💵 و ج.م pc 8,000 "
                "و 2-990101-1234567 و ٢\u0640٩٩٠٥٠٥\u0640٢٣٤٥٦٧٨ [<citation src=\"1\"></citation>]."
            )
            cleaned = scrub_national_ids_and_secrets(sample)
            for forbidden_nid in ("1234567", "٢٣٤٥٦٧٨", "citation", "[]"):
                self.assertNotIn(forbidden_nid, cleaned)
            cleaned_pub, _ = sanitize_public_text(sample)
            for forbidden in ("1950", "1075", "2700", "2800", "220", "8,000", "1234567", "٢٣٤٥٦٧٨", "citation", "[]"):
                self.assertNotIn(forbidden, cleaned_pub)
            json_safe = scrub_national_ids_and_secrets('{"append_only_events": []}')
            self.assertIn('"append_only_events": []', json_safe)

            idx_p = sb / "archive" / "profiles" / "identity_index.json"
            idx_p.write_text(
                json.dumps({"by_nickname": {"سنايب ( ج.م pc 8,000 )": ["chat_20"]}}, ensure_ascii=False),
                encoding="utf-8",
            )
            sanitize_public_archive_files(sb, apply=True)
            self.assertNotIn("8,000", idx_p.read_text(encoding="utf-8"))

            # 4) Post-LLM pricing guard (photo_analysis + unpublished numbers + no FIFO26/15-20 false positive)
            self.assertFalse(_llm_reply_respects_pricing("السعر 950 دلوقتي", pricing_published=False, pricing_quote=None, intent="price_inquiry")[0])
            self.assertFalse(_llm_reply_respects_pricing("السعر 20 USDT", pricing_published=False, pricing_quote=None, intent="price_inquiry")[0])
            self.assertTrue(_llm_reply_respects_pricing("إيصال تحويل بمبلغ 500 جنيه", pricing_published=False, pricing_quote=None, intent="photo_analysis")[0])
            self.assertFalse(_llm_reply_respects_pricing("سعر المليون 850 جنيه", pricing_published=False, pricing_quote=None, intent="photo_analysis")[0])
            q_live = {"ok": True, "gross_amount": 950, "net_payout": 950, "rate_per_1m": 950}
            self.assertTrue(_llm_reply_respects_pricing("فيفا 26 بسعر 950 جنيه", pricing_published=True, pricing_quote=q_live, intent="sell_coins")[0])
            self.assertTrue(_llm_reply_respects_pricing("التنفيذ خلال 15-20 دقيقة وسعر المليون 950 جنيه", pricing_published=True, pricing_quote=q_live, intent="sell_coins")[0])

            # Persona violations can be reset and cooldown expires cleanly
            record_provider_persona_outcome(sb, "doko", passed=False, violations=[{"type": "bot_disclosure"}])
            record_provider_persona_outcome(sb, "doko", passed=False, violations=[{"type": "bot_disclosure"}])
            self.assertFalse(is_provider_persona_allowed(sb, "doko"))
            reset_provider_persona_status(sb, "doko")
            self.assertTrue(is_provider_persona_allowed(sb, "doko"))

            # Pricing rejection must NOT exclude provider persona
            with mock.patch("engines.vision_router.VisionRouter.from_project") as m_vr2:
                m_vr2.return_value.ask_text_with_failover.return_value = {
                    "status": "done",
                    "provider": "doko",
                    "model": "m",
                    "text": "سعر المليون 7777 جنيه",
                }
                generate_smart_reply(sb, user_id=55502, user_text="عايز اشتري مليون", use_llm=True)
            self.assertTrue(is_provider_persona_allowed(sb, "doko"))

            # 5) VisionRouter cooldown_open & Shelby URL-refusal failover
            vr_obj = VisionRouter.from_project(sb)
            vr_obj._record_cooldown("doko", "rate_limit_429")
            vr_obj._record_cooldown("shelby", "rate_limit_429")
            cd_txt = vr_obj.ask_text_with_failover("test")
            self.assertEqual(cd_txt.get("status"), "cooldown_open")

            vr_img = VisionRouter.from_project(sb)
            fake_img = sb / "sample.jpg"
            fake_img.write_bytes(b"fakejpegdata")

            class _FakeShelby:
                @staticmethod
                def analyze_vision(path, question=""):
                    return {"text": "الرابط موجود، لكن مش قادر أعرض محتوى الصورة؛ ارفع الصورة نفسها"}

            class _FakeDoko:
                @staticmethod
                def analyze_vision(path, question=""):
                    return {"text": "إيصال تحويل 500 جنيه مؤكد", "model": "doko-v"}

            with mock.patch.object(vr_img, "_load_provider", side_effect=lambda p: _FakeShelby if p == "shelby" else _FakeDoko):
                img_res = vr_img.analyze_image(fake_img, preferred_provider="shelby")
            self.assertEqual(img_res.get("status"), "done")
            self.assertEqual(img_res.get("provider"), "doko")
            self.assertIn("500", img_res.get("text", ""))

            # 6) Net Meter RO read directly from pipeline.db + Bot Brain no-LIMIT-40 + closure filter
            record_network_usage(sb, provider="doko", stats={"tx_bytes": 1000, "rx_bytes": 2500, "requests": 2})
            (sb / "state" / "network_usage.json").unlink(missing_ok=True)
            nm_summary = get_network_usage_summary(sb)
            self.assertEqual(int(nm_summary.get("total_bytes", 0)), 3500)

            pipe_db = sb / "state" / "pipeline.db"
            con = sqlite3.connect(str(pipe_db))
            try:
                con.execute("CREATE TABLE IF NOT EXISTS queue_chats (chat_row_id INTEGER PRIMARY KEY, seq_num INTEGER, queue_name TEXT, status TEXT)")
                con.execute("CREATE TABLE IF NOT EXISTS chat_memories (chat_row_id INTEGER PRIMARY KEY, seq_num INTEGER, raw_count INTEGER, primary_topic TEXT, compacted_count INTEGER, updated_at TEXT, summary_text TEXT, ai_organized_json TEXT)")
                con.execute("CREATE TABLE IF NOT EXISTS media_items (msg_id INTEGER PRIMARY KEY, rel_path TEXT, polished_text TEXT, media_type TEXT, status TEXT, updated_at TEXT)")
                con.execute("CREATE TABLE IF NOT EXISTS message (_id INTEGER PRIMARY KEY, from_me INTEGER, text_data TEXT)")
                for cid_i in range(1, 51):
                    con.execute("INSERT INTO queue_chats VALUES (?, ?, 'text_queue', 'complete')", (cid_i, cid_i))
                    org = {
                        "status": "done",
                        "owner_replies": [
                            "تم اضافة الباقه بنجاح يرجى عدم فتح الحسب لحين الانتهاء" if cid_i <= 2 else f"سعر المليون النهاردة كويس يا فندم {cid_i}"
                        ],
                    }
                    con.execute(
                        "INSERT INTO chat_memories VALUES (?, ?, 5, 'coins_fc', 5, '2026-12-06T00:00:00Z', 'ملخص', ?)",
                        (cid_i, cid_i, json.dumps(org, ensure_ascii=False)),
                    )
                con.commit()
            finally:
                con.close()
            brain_res = rebuild_bot_brain(sb)
            self.assertEqual(brain_res.get("ai_organized_chats"), 50)
            for sc in BASE_SCENARIOS:
                self.assertNotIn("أخويا", sc.get("reply", ""))
                self.assertNotIn("بوسة", sc.get("reply", ""))

            # 7) Telegram bot /status@bot, unknown /set_pricing, /reset_providers, stale_turn skip
            (sb / "config" / "local_paths.json").write_text(
                json.dumps({"telegram_bot": {"token": "000000:TEST_DUMMY_TOKEN", "allowed_chat_id": 1124247595}}),
                encoding="utf-8",
            )
            sent_bot_msgs: list[str] = []
            bot_batches = [{"result": [
                {"update_id": 201, "message": {"chat": {"id": 1124247595}, "text": "/status@Quotefromyour_bot"}},
                {"update_id": 202, "message": {"chat": {"id": 1124247595}, "text": "/set_pricing sall=1000"}},
                {"update_id": 203, "message": {"chat": {"id": 1124247595}, "text": "/reset_providers"}},
                {"update_id": 204, "message": {"chat": {"id": 999999}, "text": "رسالة قديمة"}},
            ]}]

            class StopTG4(BaseException):
                pass

            def fake_tg4(token: str, method: str, data: dict, timeout: int = 30):
                if method == "getUpdates":
                    if bot_batches:
                        return bot_batches.pop(0)
                    raise StopTG4()
                if method == "sendMessage":
                    sent_bot_msgs.append(str(data["text"]))
                return {"ok": True}

            with (
                mock.patch("telegram_bot.smart_sales_bot._tg_post", side_effect=fake_tg4),
                mock.patch("telegram_bot.smart_sales_bot.generate_smart_reply", return_value={"reply": "ignored", "stale_turn": True}),
            ):
                with self.assertRaises(StopTG4):
                    run_telegram_bot(sb)
            self.assertEqual(len(sent_bot_msgs), 3)
            self.assertIn("حالة العامل اللانهائي", sent_bot_msgs[0])
            self.assertIn("معامل غير معروف: sall", sent_bot_msgs[1])
            self.assertIn("تم إعادة تفعيل", sent_bot_msgs[2])

    def test_t27_00d_audit_cleanups_and_catalog_merge(self):
        from engines.profile_dual_store import _hash_national_id
        from engines.tools_audit import run_tools_audit
        from engines.vision_router import VisionRouter

        # 1) evals/run_evals.py docstring matches actual BOT_INTENT_CASES count (29)
        import evals.run_evals as evals_mod

        actual_intents = len(evals_mod.BOT_INTENT_CASES)
        self.assertEqual(actual_intents, 29)
        self.assertIn(f"{actual_intents} Bot Intents", evals_mod.__doc__ or "")

        # 2) VisionRouter._record_net_attempt logs debug instead of crashing on persistence failure
        with tempfile.TemporaryDirectory() as td:
            sb = self._init_sandbox(td)
            vr_obj = VisionRouter.from_project(sb)
            with (
                mock.patch("engines.vision_router.record_network_usage", side_effect=OSError("disk full")),
                self.assertLogs("engines.vision_router", level="DEBUG") as cm,
            ):
                vr_obj._record_net_attempt("doko", {"requests": 1, "tx_bytes": 10, "rx_bytes": 20}, {"requests": 0, "tx_bytes": 0, "rx_bytes": 0, "total_bytes": 0}, ok=True)
            self.assertTrue(any("record_network_usage failed" in line for line in cm.output))

            # 3) _hash_national_id logs warning cleanly if privacy salt lookup throws
            with (
                mock.patch("engines.profile_dual_store._ensure_privacy_salt", side_effect=OSError("io fail")),
                self.assertLogs("engines.profile_dual_store", level="WARNING") as cm_nid,
            ):
                nid_h = _hash_national_id("29901011234567", sb)
            self.assertTrue(nid_h.startswith("nid_"))
            self.assertTrue(any("privacy_salt unavailable" in line for line in cm_nid.output))

        # 4) Live tools catalog synced with verified OSS Scout additions (64 total, 0 stale, 0 errors)
        ta = run_tools_audit(ROOT, mark_reviewed=False, sync=False)
        self.assertTrue(ta["ok"], ta.get("errors"))
        self.assertGreaterEqual(int((ta.get("counts") or {}).get("total", 0)), 64)
        self.assertEqual(ta.get("stale"), [])


if __name__ == "__main__":
    unittest.main()
