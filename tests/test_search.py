import unittest

from nexus.desktop.search import normalize_search_text


class SearchNormalizationTests(unittest.TestCase):
    def test_persian_and_arabic_keyboard_variants_share_a_key(self):
        variants = ("یادداشت‌ها", "يادداشت‌ها", "ىادداشتها")
        normalized = {normalize_search_text(value) for value in variants}
        self.assertEqual(len(normalized), 1)

    def test_latin_diacritics_and_case_are_ignored(self):
        self.assertEqual(normalize_search_text("DéVELOPMENT"), "development")

    def test_arabic_tatweel_and_diacritics_are_ignored(self):
        self.assertEqual(normalize_search_text("مُـدير"), normalize_search_text("مدير"))
    def test_unicode_format_controls_do_not_change_search_keys(self):
        plain = "Nexus desktop"
        controlled = "\u2068Nexus\u200f desktop\u2069"
        self.assertEqual(normalize_search_text(controlled), normalize_search_text(plain))
    def test_arabic_alef_variants_share_a_key(self):
        variants = ("أمان", "إمان", "آمان", "ٱمان", "امان")
        normalized = {normalize_search_text(value) for value in variants}
        self.assertEqual(len(normalized), 1)

    def test_arabic_and_persian_kaf_variants_share_a_key(self):
        self.assertEqual(normalize_search_text("كتاب"), normalize_search_text("کتاب"))

    def test_normalization_is_idempotent(self):
        value = "\u2068آموزشِ كُد‏\u2069"
        normalized = normalize_search_text(value)
        self.assertEqual(normalize_search_text(normalized), normalized)
