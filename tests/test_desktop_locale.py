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
            "C.UTF-8": "c",
            "ZH_hant_TW": "zh",
            "FA_ir.UTF-8@calendar=persian": "fa",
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

    def test_detects_rtl_script_subtags(self):
        for locale_name in ("az_Arab_AZ", "ku-Arab", "pa_Arab_PK", "en_Adlm_NG"):
            with self.subTest(locale=locale_name):
                self.assertTrue(is_rtl_locale(locale_name))
                self.assertEqual(text_alignment(locale_name), 1.0)

    def test_explicit_ltr_script_overrides_rtl_language_default(self):
        for locale_name in ("az_Latn_AZ", "ku-Latn", "uz_Cyrl_UZ"):
            with self.subTest(locale=locale_name):
                self.assertFalse(is_rtl_locale(locale_name))
                self.assertEqual(text_alignment(locale_name), 0.0)

    def test_script_subtag_is_case_insensitive_and_survives_encoding_suffix(self):
        self.assertTrue(is_rtl_locale("en_AdLm_NG.UTF-8"))
        self.assertTrue(is_rtl_locale("zh_Thaa_TW@calendar=traditional"))
        self.assertFalse(is_rtl_locale("ar_Latn_EG"))
    def test_posix_script_modifiers_override_language_direction(self):
        self.assertFalse(is_rtl_locale("ar_EG.UTF-8@latin"))
        self.assertTrue(is_rtl_locale("en_US.UTF-8@arabic"))
        self.assertFalse(is_rtl_locale("fa_IR@latin"))
        self.assertFalse(is_rtl_locale("en_US@cyrillic"))

    def test_modifier_names_are_case_insensitive(self):
        self.assertTrue(is_rtl_locale("en_US@ARABIC"))
        self.assertFalse(is_rtl_locale("fa_IR@LATIN"))

    def test_explicit_script_subtag_precedes_posix_modifier(self):
        self.assertTrue(is_rtl_locale("en_Arab_US@latin"))
        self.assertFalse(is_rtl_locale("ar_Latn_EG@arabic"))

    def test_unknown_modifier_keeps_language_default(self):
        self.assertTrue(is_rtl_locale("fa_IR@calendar=persian"))
        self.assertFalse(is_rtl_locale("en_US@calendar=gregorian"))

    def test_explicit_locale_overrides_environment(self):
        env = {"LC_ALL": "ar_EG", "LC_MESSAGES": "fa_IR", "LANG": "en_US"}
        self.assertEqual(locale_language("de_DE.UTF-8", environ=env), "de")
        self.assertFalse(is_rtl_locale("de_DE.UTF-8", environ=env))

    def test_environment_precedence_matches_desktop_locale_rules(self):
        env = {"LC_ALL": "", "LC_MESSAGES": "fa_IR.UTF-8", "LANG": "en_US.UTF-8"}
        self.assertEqual(locale_language(environ=env), "fa")
        env["LC_ALL"] = "ar_EG"
        self.assertEqual(locale_language(environ=env), "ar")


if __name__ == "__main__":
    unittest.main()