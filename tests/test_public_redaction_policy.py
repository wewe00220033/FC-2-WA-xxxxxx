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


if __name__ == "__main__":
    unittest.main()
