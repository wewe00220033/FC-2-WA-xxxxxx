# -*- coding: utf-8 -*-
"""Comprehensive unit tests for DEC-021 enterprise modules (Dual Profiles, Anti-Fraud, Pricing Guard, GAN/HITL, OrderOps, Shards)."""

from __future__ import annotations

import json
import pathlib
import shutil
import sqlite3
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

from engines.archive_packer import build_cloud_vision_offload_plan, pack_chats_for_github  # noqa: E402
from engines.gan_trainer import (  # noqa: E402
    evaluate_candidate_with_evidence,
    load_hitl_queue,
    record_hitl_decision,
    run_gan_self_play_session,
    verify_four_layers_with_self_review,
)
from engines.memory_compactor import init_memory_fts  # noqa: E402
from engines.order_ops import (  # noqa: E402
    advance_account_intake,
    audit_coin_drift,
    check_due_followups,
    evaluate_backup_codes_submission,
    record_coin_snapshot,
    record_internal_withdrawal,
    register_order_intent,
)
from engines.pipeline_orchestrator import _open_pipeline_db  # noqa: E402
from engines.pricing_calculator import (  # noqa: E402
    calculate_payout,
    parse_coin_amount_millions,
    save_manual_pricing,
)
from engines.profile_dual_store import (  # noqa: E402
    attempt_mutate_raw_profile,
    compare_profiles,
    ensure_immutable_raw_profile,
    investigate_identity_claim,
    rebuild_identity_index,
    upsert_smart_profile,
)
from telegram_bot.simulator import generate_smart_reply  # noqa: E402


class TestEnterpriseSuite(unittest.TestCase):
    def _init_sandbox(self, td: str) -> pathlib.Path:
        sb = pathlib.Path(td)
        (sb / "config").mkdir(parents=True, exist_ok=True)
        (sb / "state").mkdir(parents=True, exist_ok=True)
        (sb / "archive" / "knowledge").mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "config" / "settings.json", sb / "config" / "settings.json")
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


if __name__ == "__main__":
    unittest.main()
