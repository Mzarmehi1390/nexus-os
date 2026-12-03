import unittest

from nexus.desktop.locale import is_rtl_locale, locale_language, text_alignment


class DesktopLocaleTests(unittest.TestCase):
    def test_normalizes_locale_variants(self):
        cases = {
            "fa_IR.UTF-8": "fa",
            "fa-IR": "fa",
            "ar_EG@euro": "ar",
            "en_US.UTF-8": "en",
            "C": "c",
            "": "",
        }
        for locale_name, expected in cases.items():
            with self.subTest(locale=locale_name):
                self.assertEqual(locale_language(locale_name), expected)

    def test_recognizes_supported_rtl_languages(self):
        for language in ("ar", "fa", "he", "ur", "ps", "sd", "ug", "yi"):
            with self.subTest(language=language):
                self.assertTrue(is_rtl_locale(language))
                self.assertEqual(text_alignment(language), 1.0)

    def test_ltr_languages_keep_left_start_alignment(self):
        for locale_name in ("en_US.UTF-8", "de_DE", "fr-FR", "C"):
            with self.subTest(locale=locale_name):
                self.assertFalse(is_rtl_locale(locale_name))
                self.assertEqual(text_alignment(locale_name), 0.0)

    def test_environment_precedence_matches_desktop_locale_rules(self):
        env = {"LC_ALL": "", "LC_MESSAGES": "fa_IR.UTF-8", "LANG": "en_US.UTF-8"}
        self.assertEqual(locale_language(environ=env), "fa")
        env["LC_ALL"] = "ar_EG"
        self.assertEqual(locale_language(environ=env), "ar")


if __name__ == "__main__":
    unittest.main()
