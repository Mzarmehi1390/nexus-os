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
