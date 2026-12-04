# -*- coding: utf-8 -*-
"""Tests for DEC-013 configurable public redaction policy and upgraded price rules."""

from __future__ import annotations

import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

from guards.public_repo_sanitizer import (  # noqa: E402
    active_public_rules,
    sanitize_public_text,
)


class TestPublicRedactionPolicy(unittest.TestCase):
    def test_closed_legacy_policy_keeps_emails_phones_creds_fb_and_strips_prices_ids_tokens(self) -> None:
        sample = (
            "بيانات حساب قديم مقفول: test_legacy@gmail.com رقم 01012345678 و @201122334455 "
            "password: oldpass99 رابط https://www.facebook.com/old.account.99 "
            "<citation src='1'>مرجع</citation> <badge>ok</badge> "
            "رقم قومي 29901011234567 توكن ghp_1234567890abcdef1234 "
            "سعر الكاش 750 جنيه وكمان ب 1500"
        )
        rules = active_public_rules(ROOT)
        cleaned, hits = sanitize_public_text(sample, rules=rules)

        # Allowed unmasked per closed-legacy policy
        self.assertIn("test_legacy@gmail.com", cleaned)
        self.assertIn("01012345678", cleaned)
        self.assertIn("@201122334455", cleaned)
        self.assertIn("password: oldpass99", cleaned)
        self.assertIn("https://www.facebook.com/old.account.99", cleaned)

        # Still strictly stripped/redacted
        self.assertNotIn("<citation", cleaned)
        self.assertNotIn("<badge", cleaned)
        self.assertNotIn("29901011234567", cleaned)
        self.assertNotIn("ghp_1234567890abcdef1234", cleaned)
        self.assertNotIn("750 جنيه", cleaned)
        self.assertNotIn("ب 1500", cleaned)
        self.assertIn("[REDACTED_NATIONAL_ID]", cleaned)
        self.assertIn("[REDACTED_TOKEN]", cleaned)
        self.assertIn("[REDACTED_PRICE]", cleaned)
        self.assertTrue(any(h.rule_id == "colloquial_cash_price" for h in hits))

    def test_default_sanitize_public_text_still_redacts_all_when_rules_none(self) -> None:
        sample = "ايميل test@example.com رقم 01012345678 باسورد password: abc123 رابط https://facebook.com/x.user.1"
        cleaned, _ = sanitize_public_text(sample)
        self.assertIn("[REDACTED_EMAIL]", cleaned)
        self.assertIn("[REDACTED_PHONE]", cleaned)
        self.assertIn("[REDACTED_CREDENTIAL]", cleaned)
        self.assertIn("[REDACTED_SOCIAL_LINK]", cleaned)

    def test_comma_thousands_and_arabic_indic_digits(self) -> None:
        sentence = "لكن الحج ب 200,000، وكمان ب ١٥٠٠ وبـ٥٠٠ و ب ٢٠٠,٠٠٠ وسعر ٧٥٠ جنيه"
        cleaned, _ = sanitize_public_text(sentence, rules=active_public_rules(ROOT))
        self.assertNotIn("200,000", cleaned)
        self.assertNotIn("[REDACTED_PRICE],000", cleaned)
        self.assertNotIn("١٥٠٠", cleaned)
        self.assertNotIn("٥٠٠", cleaned)
        self.assertNotIn("٢٠٠,٠٠٠", cleaned)
        self.assertNotIn("٧٥٠", cleaned)
        self.assertIn("ب [REDACTED_PRICE]", cleaned)

    def test_non_price_context_and_units_preserved(self) -> None:
        preserved_cases = [
            "الجو ب 105 درجة النهارده",
            "استنيت ب 3000 ثانية والرد مجاش",
            "الأتوبيس ب 450 دقيقة بس",
            "المسافة ب 250 متر من الشارع",
            "معايا ب 500K كوينز للبيع",
            "المطلوب ب 300 الف كوين",
            "اللاعب ريت 92 ب 500",
            "السيريال كود 12345",
        ]
        rules = active_public_rules(ROOT)
        for text in preserved_cases:
            cleaned, hits = sanitize_public_text(text, rules=rules)
            self.assertEqual(cleaned, text, f"False price redaction on {text!r} -> {cleaned!r}")
            self.assertEqual(hits, [])

    def test_round4_leaks_and_false_positives_fixed(self) -> None:
        rules = active_public_rules(ROOT)
        # 1. Year-like 4-digit numbers used with price preposition (ب 2000) & chained alternatives (أو 950)
        for sample, forbidden in [
            ("الفول ب 2000 والبرايمري ب 950", ("2000", "950")),
            ("فئة $20 بسعر 76 ر.س وكارت 100 ب 285 ريال", ("$20", "76 ر.س", "285 ريال")),
            ("متاح بسعر 50.", ("بسعر 50",)),
            ("Primary ب 900 أو 950", ("900", "950")),
        ]:
            cleaned, _ = sanitize_public_text(sample, rules=rules)
            for token in forbidden:
                self.assertNotIn(token, cleaned, f"Leaked {token!r} in {cleaned!r}")
            self.assertIn("[REDACTED_PRICE]", cleaned)

        # 2. Non-price count nouns (1000 عميل / 1500 موظف) must not be redacted as prices
        non_price = "بيلعب ب 1000 عميل وبيشتغل ب 1500 موظف"
        cleaned_np, hits_np = sanitize_public_text(non_price, rules=rules)
        self.assertEqual(cleaned_np, non_price)
        self.assertEqual(hits_np, [])

    def test_chat_organizer_redaction_delegates_to_unified_policy(self) -> None:
        from engines.chat_organizer import _redact_sensitive

        cleaned = _redact_sensitive("legacy@example.com — الفول ب 2000", root_path=ROOT)
        self.assertIn("legacy@example.com", cleaned)
        self.assertNotIn("2000", cleaned)
        self.assertIn("[REDACTED_PRICE]", cleaned)

    def test_round5_api_keys_dollars_j_ranges_citations_and_cache_isolation(self) -> None:
        import json
        import shutil
        import sqlite3
        import tempfile
        from engines.memory_compactor import upsert_chat_memory
        from engines.pipeline_orchestrator import _inspect_existing_queue_progress, _open_pipeline_db, search_memory_fts

        rules = active_public_rules(ROOT)

        # P0: hex API keys MUST NOT be bypassed by SHIELD_PATTERNS (assembled dynamically for repo secret scanners)
        hex32 = "a1b2c3d4" * 4
        hex64 = "a1b2c3d4" * 8
        for secret in (
            "KEY=" + "sk-" + hex32,
            "KEY=" + "sk-" + "or-v1-" + hex64,
        ):
            cleaned, hits = sanitize_public_text(secret, rules=rules)
            self.assertEqual(cleaned, "KEY=[REDACTED_TOKEN]")
            self.assertEqual([h.rule_id for h in hits], ["token"])

        # P1: Arabic dollars, short 'ج', £/€, price ranges ('لـ'), decimals (11.5), 2-digit colloquial prices, GenUI tags
        for txt, leaks in [
            ("دفع 21.91 دولار وأكونت ب 80 دولار والأسعار من 100 إلى 500 مصري", ("21.91", "80 دولار", "100", "500")),
            ("بأسعار من 675 لـ 2300 وباعوا ب 11.5 و 12", ("675", "2300", "11.5", ".5", " 12")),
            ("Rank 1 - 1800ج وتأهل 100ج و٤٥ ج و£ 463.536", ("1800ج", "100ج", "٤٥ ج", "463.536")),
            ("المليون ب 1800 أو 2000 وبسعر 1850 - 1950 و ب 50", ("1800", "2000", "1850", "1950", "50")),
            (
                'مرجع ([citation src="1">) [citation src="2"]x[/citation] <button size="sm"><icon name="copy"/>نسخ</button><title>2R</title>',
                ("citation", "<button", "<icon", "<title"),
            ),
        ]:
            out, _ = sanitize_public_text(txt, rules=rules)
            for tk in leaks:
                self.assertNotIn(tk, out, f"Leaked {tk!r} inside {out!r}")

        # P2: Non-price specs (OVR/frames/data/followers/calendar) stay untouched
        for safe in (
            "الشاشة ب 120 فريم والنت ب 500 ميجا والحساب ب 1000 متابعين وب 300 طلب وب 2800 فيفا بوينت",
            "اللاعب Ederson (GK) بـ 88 OVR ومن 2023 إلى 2025 في FC 26 و 1000 عميل و 1500 موظف",
        ):
            out_s, hits_s = sanitize_public_text(safe, rules=rules)
            self.assertEqual(out_s, safe)
            self.assertEqual(hits_s, [])

        # P1/P2: FTS5 table & snippet sanitization + ai_organized_json chat_row_id isolation
        with tempfile.TemporaryDirectory() as td:
            sb = pathlib.Path(td)
            (sb / "config").mkdir(parents=True, exist_ok=True)
            (sb / "state").mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / "config" / "settings.json", sb / "config" / "settings.json")
            dbp = sb / "state" / "pipeline.db"
            con = _open_pipeline_db(dbp)
            dyn_tok = "sk-" + ("a1b2c3d4" * 4)
            try:
                upsert_chat_memory(
                    con,
                    seq_num=1,
                    chat_row_id=101,
                    canonical_jid="chat_101",
                    compacted={
                        "primary_topic": "coins_fc",
                        "raw_messages_count": 3,
                        "compacted_messages_count": 2,
                        "greeting_noise_dropped": 0,
                        "polished_compacted": f"كوينز بسعر 500 جنيه {dyn_tok} <citation src='1'>bad</citation>",
                    },
                    ai_organized={"status": "done", "organized": {"summary_ar": "سعر الكوينز"}},
                    root_path=sb,
                )
                # Stored FTS5 / chat_memories summary_text MUST already be sanitized at write time
                stored_sum = con.execute("SELECT summary_text FROM chat_memories_fts WHERE rowid=1").fetchone()[0]
                self.assertNotIn("500 جنيه", stored_sum)
                self.assertNotIn("sk-", stored_sum)
                self.assertNotIn("<citation", stored_sum)

                # Same chat_row_id with ai_organized=None preserves cached ai_organized_json
                upsert_chat_memory(
                    con,
                    seq_num=1,
                    chat_row_id=101,
                    canonical_jid="chat_101",
                    compacted={"primary_topic": "coins_fc", "raw_messages_count": 3, "compacted_messages_count": 2, "greeting_noise_dropped": 0, "polished_compacted": "كوينز بسعر 500 جنيه"},
                    ai_organized=None,
                    root_path=sb,
                )
                row_ai = con.execute("SELECT ai_organized_json FROM chat_memories WHERE seq_num=1").fetchone()[0]
                self.assertTrue(json.loads(row_ai).get("status") == "done")

                # Different chat_row_id with ai_organized=None MUST NOT inherit previous customer's ai_organized_json
                upsert_chat_memory(
                    con,
                    seq_num=1,
                    chat_row_id=202,
                    canonical_jid="chat_202",
                    compacted={"primary_topic": "accounts_sharing", "raw_messages_count": 1, "compacted_messages_count": 1, "greeting_noise_dropped": 0, "polished_compacted": "اكونت برايمري"},
                    ai_organized=None,
                    root_path=sb,
                )
                row_ai_202 = con.execute("SELECT ai_organized_json FROM chat_memories WHERE seq_num=1 AND chat_row_id=202").fetchone()[0]
                self.assertEqual(row_ai_202, "")

                con.execute(
                    "INSERT INTO media_items(msg_id, queue_seq_num, chat_row_id, media_type, rel_path, status, updated_at) VALUES (10, 1, 202, 'voice', 'a.opus', 'done', '2026-12-04')"
                )
                con.commit()
                _, p_media, *_ = _inspect_existing_queue_progress(con)
                self.assertEqual(p_media, 1)
            finally:
                con.close()

            # Re-check FTS snippet for seq 1 (now chat_202 with اكونت)
            snips = search_memory_fts(sb, "اكونت", limit=5, include_snippets=True)
            self.assertEqual(len(snips), 1)

    def test_dec017_markdown_colon_gap_ranges_tiers_emoji_cash_and_cite_tags(self) -> None:
        from engines.vision_router import VisionRouter

        rules = active_public_rules(ROOT)
        samples = [
            ("السعر :  *`2,550`*\nالسعر :  *`2,650`*", ("2,550", "2,650")),
            (
                "8.KLONI STORE (💵1200)(🦈1400) والأسعار المعلنة في الاسم بتتغير من 1500 لـ 1200. وبأسعار من 500 لحد [REDACTED_PRICE]",
                ("1200", "1400", "1500", "500"),
            ),
            (
                "- **FULL: 3100**\nPS4 Primary: 900\nStandard = 1650 وUltimate = 2050\n1050 برايمري التيمت\nPrimary Share التميت ps4 740",
                ("3100", "900", "1650", "2050", "1050", "740"),
            ),
            (
                'مرجع <Cite refs={["x"]}/> <Link ref="y" title="z"/> '
                '<RelatedSearchTerms><suggestions>[{"s":1}]</suggestions></RelatedSearchTerms> '
                '<grid columns={2}><grid-item><caption color="secondary">ملاحظة</caption></grid-item></grid> [[src:3]]',
                ("<Cite", "<Link", "<RelatedSearchTerms", "<suggestions", "<grid", "<caption", "[[src:3]]"),
            ),
        ]
        for raw, leaks in samples:
            out, _ = sanitize_public_text(raw, rules=rules)
            for lk in leaks:
                self.assertNotIn(lk, out, f"Leaked {lk!r} inside {out!r}")

        # Balanced Markdown wrapper on labeled price
        bal_out, _ = sanitize_public_text("- **FULL: 3100**", rules=rules)
        self.assertEqual(bal_out, "- **FULL: [REDACTED_PRICE]**")

        # VisionRouter._clean_provider_text delegates single-source _TAG_STRIP_RE
        cleaned_v = VisionRouter._clean_provider_text('ok <Cite refs={["x"]}/> <RelatedSearchTerms><suggestions>[1]</suggestions></RelatedSearchTerms> [[src:2]]')
        self.assertEqual(cleaned_v, "ok")

        # Futbin massive coins / backup codes / phone-after-PRIMARY / Ederson OVR stay preserved
        preserve = "السعر الكلي: **5,256,550** كوينز و 2,575,000 coin وقائمة بـ **10 backup codes** و Ederson (GK) بـ 88 OVR و PRIMARY: `010 825 0978`"
        keep_rules = set(rules)
        p_out, p_hits = sanitize_public_text(preserve, rules=keep_rules)
        self.assertEqual(p_out, preserve)
        self.assertEqual(p_hits, [])

    def test_dec018_symmetric_pairs_space_thousands_and_multiline_safety(self) -> None:
        rules = active_public_rules(ROOT)
        leak_samples = [
            ("بأسعار أقل من السوق (100 و[REDACTED_PRICE]) وبأربع فئات أسعار بين 1100 و[REDACTED_PRICE]", ("100", "1100")),
            ("`4700-[REDACTED_PRICE]` و `ArabUnitedSnipe1 350-[REDACTED_PRICE]` و سعر *2,000* و بـ\"500\" و Price: 500", ("4700", "350", "2,000", "500")),
            ("بأسعار أقل من السوق (100 و 250) وأسعار بين 1100 و 1500", ("100", "250", "1100", "1500")),
            ("والطلب بـ 5 900، 5 800 و اسعار 1 800 و 2 650 و رانك ١ ٥٠٠", ("5 900", "5 800", "800", "650", "٥٠٠")),
        ]
        for raw, leaks in leak_samples:
            out, _ = sanitize_public_text(raw, rules=rules)
            for lk in leaks:
                self.assertNotIn(lk, out, f"Leaked {lk!r} inside {out!r}")

        # Must NEVER cross newlines to corrupt MC 94 or touch Futbin auction coin labels / single-digit Ranks
        safe_multiline = (
            "  - MC 93 و MC 94\n"
            "  - [REDACTED_PRICE]، وZAG 91\n"
            "Start Price: 453,000 و Buy Now Price: 454,000 و Total Price: 910,000 و بين 4,300 و 12,000 coin و Rank 1 - [REDACTED_PRICE]"
        )
        m_out, m_hits = sanitize_public_text(safe_multiline, rules=rules)
        self.assertEqual(m_out, safe_multiline)
        self.assertEqual(m_hits, [])


if __name__ == "__main__":
    unittest.main()
