import os
from pathlib import Path
import tempfile
import unittest

from nexus.desktop.preferences import PreferenceError, ThemePreferences


class ThemePreferencesTests(unittest.TestCase):
    def test_default_is_system_without_creating_a_theme_file(self):
        with tempfile.TemporaryDirectory() as directory:
            preferences = ThemePreferences(directory)
            self.assertEqual(preferences.get_theme(), "system")
            self.assertFalse(preferences.path.exists())

    def test_theme_round_trips_and_is_private(self):
        with tempfile.TemporaryDirectory() as directory:
            preferences = ThemePreferences(directory)
            result = preferences.set_theme("dark")
            self.assertEqual(preferences.get_theme(), "dark")
            self.assertEqual(result["applied"], "false")
            self.assertEqual(preferences.path.stat().st_mode & 0o777, 0o600)

    def test_invalid_theme_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            preferences = ThemePreferences(directory)
            with self.assertRaises(PreferenceError):
                preferences.set_theme("midnight")

    def test_relative_config_home_is_rejected(self):
        with self.assertRaises(PreferenceError):
            ThemePreferences("relative/config")

    def test_symlinked_nexus_directory_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outside = root / "outside"
            outside.mkdir()
            (root / "nexus").symlink_to(outside, target_is_directory=True)
            with self.assertRaises(PreferenceError):
                ThemePreferences(root).set_theme("light")

    def test_symlinked_theme_file_is_rejected_on_read(self):
        with tempfile.TemporaryDirectory() as directory:
            preferences = ThemePreferences(directory)
            preferences.directory.mkdir()
            target = Path(directory) / "outside"
            target.write_text("dark", encoding="ascii")
            preferences.path.symlink_to(target)
            with self.assertRaises(PreferenceError):
                preferences.get_theme()


if __name__ == "__main__":
    unittest.main()
