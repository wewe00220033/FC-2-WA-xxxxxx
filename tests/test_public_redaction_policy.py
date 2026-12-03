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


if __name__ == "__main__":
    unittest.main()
