import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from nexus.desktop.preferences import ConfigHomeMissing, PreferenceError, ThemePreferences


class ThemePreferencesTests(unittest.TestCase):
    def test_default_is_system_without_creating_a_theme_file_or_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            preferences = ThemePreferences(directory)
            self.assertEqual(preferences.get_theme(), "system")
            self.assertFalse(preferences.directory.exists())
            self.assertFalse(preferences.path.exists())

    def test_missing_config_home_reads_default_without_creating_directories(self):
        with tempfile.TemporaryDirectory() as directory:
            config_home = Path(directory) / "missing" / "config"
            preferences = ThemePreferences(config_home)
            self.assertEqual(preferences.get_theme(), "system")
            self.assertFalse(config_home.exists())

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

    def test_successful_replace_does_not_run_temporary_file_cleanup(self):
        with tempfile.TemporaryDirectory() as directory:
            preferences = ThemePreferences(directory)
            with mock.patch("nexus.desktop.preferences.os.unlink", side_effect=PermissionError):
                result = preferences.set_theme("dark")
            self.assertEqual(result["stored"], "true")
            self.assertEqual(preferences.get_theme(), "dark")

    def test_missing_config_home_has_a_distinct_error(self):
        with tempfile.TemporaryDirectory() as directory:
            preferences = ThemePreferences(Path(directory) / "missing")
            with self.assertRaises(ConfigHomeMissing):
                preferences._open_config_home(create=False)

    def test_config_home_removed_after_stat_is_not_reported_as_initially_missing(self):
        with tempfile.TemporaryDirectory() as directory:
            config_home = Path(directory) / "config"
            config_home.mkdir()
            preferences = ThemePreferences(config_home)
            original_open = os.open
            removed = False

            def remove_before_open(path, flags, *args, **kwargs):
                nonlocal removed
                if path == "config" and kwargs.get("dir_fd") is not None and not removed:
                    config_home.rmdir()
                    removed = True
                return original_open(path, flags, *args, **kwargs)

            with mock.patch("nexus.desktop.preferences.os.open", side_effect=remove_before_open):
                with self.assertRaises(PreferenceError) as raised:
                    preferences._open_config_home(create=False)
            self.assertTrue(removed)
            self.assertNotIsInstance(raised.exception, ConfigHomeMissing)

    def test_relative_config_home_is_rejected(self):
        with self.assertRaises(PreferenceError):
            ThemePreferences("relative/config")

    def test_symlinked_config_home_ancestor_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            real_parent = root / "real"
            real_parent.mkdir()
            linked_parent = root / "linked"
            linked_parent.symlink_to(real_parent, target_is_directory=True)
            preferences = ThemePreferences(linked_parent / "config")
            with self.assertRaises(PreferenceError):
                preferences.set_theme("dark")

    def test_symlinked_nexus_directory_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outside = root / "outside"
            outside.mkdir()
            (root / "nexus").symlink_to(outside, target_is_directory=True)
            with self.assertRaises(PreferenceError):
                ThemePreferences(root).set_theme("light")

    def test_symlinked_config_home_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outside = root / "outside"
            outside.mkdir()
            linked = root / "linked"
            linked.symlink_to(outside, target_is_directory=True)
            with self.assertRaises(PreferenceError):
                ThemePreferences(linked).set_theme("dark")

    def test_theme_file_swap_to_symlink_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            preferences = ThemePreferences(directory)
            preferences.set_theme("light")
            target = Path(directory) / "outside"
            target.write_text("dark", encoding="ascii")
            original_open = os.open
            swapped = False

            def swapping_open(path, flags, *args, **kwargs):
                nonlocal swapped
                if path == "theme" and kwargs.get("dir_fd") is not None and not swapped:
                    os.unlink("theme", dir_fd=kwargs["dir_fd"])
                    os.symlink(target, "theme", dir_fd=kwargs["dir_fd"])
                    swapped = True
                return original_open(path, flags, *args, **kwargs)

            with mock.patch("nexus.desktop.preferences.os.open", side_effect=swapping_open):
                with self.assertRaises(PreferenceError):
                    preferences.get_theme()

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
