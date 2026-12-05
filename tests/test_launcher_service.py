import os
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from nexus.desktop.launcher import LauncherService
from nexus.desktop.preferences import PreferenceError


class LauncherServiceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.apps = {
            "org.nexus.CodeEditor": ("/usr/bin/true",),
            "org.nexus.Terminal": ("/usr/bin/true",),
            "org.nexus.FileManager": ("/usr/bin/true",),
        }
        self.launcher = LauncherService(
            self.apps,
            self.temporary.name,
            categories={"org.nexus.CodeEditor": "Development"},
        )

    def test_lists_apps_in_stable_order_with_metadata(self):
        entries = self.launcher.list_applications()
        self.assertEqual([entry.desktop_id for entry in entries], sorted(self.apps))
        editor = next(item for item in entries if item.desktop_id.endswith("CodeEditor"))
        self.assertEqual(editor.name, "Code Editor")
        self.assertEqual(editor.category, "Development")
        self.assertFalse(editor.favorite)

    def test_favorites_filter_requires_boolean(self):
        for value in (1, 0, None, "true"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self.launcher.list_applications(favorites_only=value)

    def test_list_categories_excludes_hidden_apps_and_skips_preferences(self):
        metadata = {
            "org.nexus.CodeEditor": type("Metadata", (), {
                "category": "Development", "visible": True
            })(),
            "org.nexus.Terminal": type("Metadata", (), {
                "category": "Hidden", "visible": False
            })(),
        }
        launcher = LauncherService(self.apps, self.temporary.name, metadata=metadata)
        with patch.object(launcher, "_read_favorites", side_effect=AssertionError("unexpected preference read")):
            self.assertEqual(launcher.list_categories(), ("Development", "Other"))

    def test_search_matches_display_name_and_id(self):
        self.assertEqual(
            [item.desktop_id for item in self.launcher.list_applications("terminal")],
            ["org.nexus.Terminal"],
        )
        self.assertEqual(
            [item.desktop_id for item in self.launcher.list_applications("org.nexus.file")],
            ["org.nexus.FileManager"],
        )

    def test_search_matches_multiple_terms_across_metadata_fields(self):
        self.assertEqual(
            [item.desktop_id for item in self.launcher.list_applications("code development")],
            ["org.nexus.CodeEditor"],
        )
        self.assertEqual(
            [item.desktop_id for item in self.launcher.list_applications("DEVELOPMENT code")],
            ["org.nexus.CodeEditor"],
        )
        self.assertEqual(self.launcher.list_applications("code missing"), [])

    def test_search_ignores_persian_diacritics_and_tatweel(self):
        metadata = {
            "org.nexus.CodeEditor": type("Metadata", (), {
                "name": "ویرایشگرِ کُـد", "category": "Development", "visible": True
            })(),
        }
        launcher = LauncherService(self.apps, self.temporary.name, metadata=metadata)
        self.assertEqual(
            [entry.desktop_id for entry in launcher.list_applications("ویرایشگر کد")],
            ["org.nexus.CodeEditor"],
        )

    def test_search_normalizes_arabic_and_persian_keyboard_variants(self):
        metadata = {
            "org.nexus.CodeEditor": type("Metadata", (), {
                "name": "یادداشتگر", "category": "Development", "visible": True
            })(),
        }
        launcher = LauncherService(self.apps, self.temporary.name, metadata=metadata)
        self.assertEqual(
            [entry.desktop_id for entry in launcher.list_applications("يادداشتگر")],
            ["org.nexus.CodeEditor"],
        )

    def test_search_ignores_latin_diacritics_and_unicode_composition(self):
        metadata = {
            "org.nexus.CodeEditor": type("Metadata", (), {
                "name": "Café Editor", "category": "Development", "visible": True
            })(),
        }
        launcher = LauncherService(self.apps, self.temporary.name, metadata=metadata)
        self.assertEqual(
            [entry.desktop_id for entry in launcher.list_applications("cafe")],
            ["org.nexus.CodeEditor"],
        )
        self.assertEqual(
            [entry.desktop_id for entry in launcher.list_applications("cafe\u0301")],
            ["org.nexus.CodeEditor"],
        )

    def test_favorites_round_trip_and_filter(self):
        self.launcher.set_favorite("org.nexus.Terminal", True)
        self.assertTrue(self.launcher.list_applications("terminal")[0].favorite)
        self.assertEqual(
            [item.desktop_id for item in self.launcher.list_applications(favorites_only=True)],
            ["org.nexus.Terminal"],
        )
        self.launcher.set_favorite("org.nexus.Terminal", False)
        self.assertEqual(self.launcher.list_applications(favorites_only=True), [])
        self.assertEqual(self.launcher.favorites_path.stat().st_mode & 0o777, 0o600)

    def test_favorites_are_prioritized_with_stable_order(self):
        self.launcher.set_favorite("org.nexus.Terminal", True)
        self.launcher.set_favorite("org.nexus.CodeEditor", True)
        entries = self.launcher.list_applications()
        self.assertEqual(
            [entry.desktop_id for entry in entries],
            ["org.nexus.CodeEditor", "org.nexus.Terminal", "org.nexus.FileManager"],
        )
        self.assertEqual(
            [entry.desktop_id for entry in self.launcher.list_applications(favorites_only=True)],
            ["org.nexus.CodeEditor", "org.nexus.Terminal"],
        )

    def test_setting_existing_favorite_state_skips_disk_write(self):
        with patch.object(self.launcher, "_write_favorites") as write:
            self.launcher.set_favorite("org.nexus.Terminal", False)
            write.assert_not_called()
        self.launcher.set_favorite("org.nexus.Terminal", True)
        with unittest.mock.patch.object(self.launcher, "_write_favorites") as write:
            self.launcher.set_favorite("org.nexus.Terminal", True)
            write.assert_not_called()

    def test_unknown_app_cannot_be_favorited(self):
        with self.assertRaises(ValueError):
            self.launcher.set_favorite("org.malicious.Command", True)

    def test_corrupt_favorites_fail_closed(self):
        self.launcher.directory.mkdir()
        self.launcher.favorites_path.write_text('["org.unknown.App"]', encoding="utf-8")
        with self.assertRaises(PreferenceError):
            self.launcher.list_applications()

    def test_symlink_favorites_rejected(self):
        self.launcher.directory.mkdir()
        target = Path(self.temporary.name) / "outside.json"
        target.write_text("[]", encoding="utf-8")
        self.launcher.favorites_path.symlink_to(target)
        with self.assertRaises(PreferenceError):
            self.launcher.list_applications()

    def test_symlink_config_directory_rejected(self):
        target = Path(self.temporary.name) / "real-nexus"
        target.mkdir(mode=0o700)
        self.launcher.directory.symlink_to(target, target_is_directory=True)
        with self.assertRaises(PreferenceError):
            self.launcher.list_applications()
        with self.assertRaises(PreferenceError):
            self.launcher.set_favorite("org.nexus.Terminal", True)

    def test_missing_config_home_has_no_favorites(self):
        missing_home = Path(self.temporary.name) / "not-created"
        launcher = LauncherService(self.apps, missing_home)
        self.assertEqual(launcher.list_applications()[0].favorite, False)
        self.assertFalse(missing_home.exists())

    def test_broken_symlink_config_home_is_rejected(self):
        target = Path(self.temporary.name) / "missing-target"
        linked_home = Path(self.temporary.name) / "linked-config"
        linked_home.symlink_to(target, target_is_directory=True)
        launcher = LauncherService(self.apps, linked_home)
        with self.assertRaises(PreferenceError):
            launcher.list_applications()

    def test_symlinked_config_home_ancestor_is_rejected(self):
        root = Path(self.temporary.name)
        real_parent = root / "real-parent"
        real_parent.mkdir()
        linked_parent = root / "linked-parent"
        linked_parent.symlink_to(real_parent, target_is_directory=True)
        launcher = LauncherService(self.apps, linked_parent / "config")
        with self.assertRaises(PreferenceError):
            launcher.set_favorite("org.nexus.Terminal", True)
        self.assertFalse((real_parent / "config").exists())

    def test_config_directory_swap_to_symlink_is_rejected(self):
        self.launcher.directory.mkdir(mode=0o700)
        moved = Path(self.temporary.name) / "moved-nexus"
        target = Path(self.temporary.name) / "target-nexus"
        target.mkdir(mode=0o700)
        real_open = os.open
        swapped = False

        def swap_before_open(path, flags, *args, **kwargs):
            nonlocal swapped
            if path == "nexus" and kwargs.get("dir_fd") is not None and not swapped:
                self.launcher.directory.rename(moved)
                self.launcher.directory.symlink_to(target, target_is_directory=True)
                swapped = True
            return real_open(path, flags, *args, **kwargs)

        with patch("nexus.desktop.launcher.os.open", side_effect=swap_before_open):
            with self.assertRaises(PreferenceError):
                self.launcher.list_applications()
        self.assertTrue(swapped)
        self.assertTrue(moved.is_dir())

    def test_failed_replace_preserves_existing_favorites_and_cleans_temporary_file(self):
        self.launcher.directory.mkdir(mode=0o700)
        self.launcher.favorites_path.write_text("[]\n", encoding="utf-8")
        self.launcher.favorites_path.chmod(0o600)
        with patch("nexus.desktop.launcher.os.replace", side_effect=OSError("replace failed")):
            with self.assertRaises(PreferenceError):
                self.launcher.set_favorite("org.nexus.Terminal", True)
        self.assertEqual(self.launcher.favorites_path.read_text(encoding="utf-8"), "[]\n")
        self.assertEqual(list(self.launcher.directory.glob(".launcher-favorites-*")), [])
    def test_successful_replace_does_not_run_temporary_file_cleanup(self):
        with patch("nexus.desktop.launcher.os.unlink", side_effect=OSError("cleanup should not run")) as unlink:
            self.launcher.set_favorite("org.nexus.Terminal", True)
        unlink.assert_not_called()
        self.assertEqual(
            self.launcher.favorites_path.read_text(encoding="utf-8"),
            '["org.nexus.Terminal"]\n',
        )

    def test_favorites_file_swap_to_symlink_is_rejected(self):
        self.launcher.directory.mkdir(mode=0o700)
        self.launcher.favorites_path.write_text("[]", encoding="utf-8")
        target = Path(self.temporary.name) / "outside.json"
        target.write_text("[]", encoding="utf-8")
        real_open = os.open
        swapped = False

        def swap_before_open(path, flags, *args, **kwargs):
            nonlocal swapped
            if path == "launcher-favorites.json" and kwargs.get("dir_fd") is not None and not swapped:
                self.launcher.favorites_path.unlink()
                self.launcher.favorites_path.symlink_to(target)
                swapped = True
            return real_open(path, flags, *args, **kwargs)

        with patch("nexus.desktop.launcher.os.open", side_effect=swap_before_open):
            with self.assertRaises(PreferenceError):
                self.launcher.list_applications()
        self.assertTrue(swapped)
        self.assertEqual(target.read_text(encoding="utf-8"), "[]")

    def test_group_or_world_accessible_config_directory_rejected(self):
        self.launcher.directory.mkdir()
        for mode in (0o750, 0o705):
            with self.subTest(mode=oct(mode)):
                self.launcher.directory.chmod(mode)
                with self.assertRaises(PreferenceError):
                    self.launcher.list_applications()
                with self.assertRaises(PreferenceError):
                    self.launcher.set_favorite("org.nexus.Terminal", True)
    def test_duplicate_favorites_rejected(self):
        self.launcher.directory.mkdir()
        self.launcher.favorites_path.write_text(
            '["org.nexus.Terminal", "org.nexus.Terminal"]', encoding="utf-8"
        )
        with self.assertRaises(PreferenceError):
            self.launcher.list_applications()
    def test_world_readable_favorites_rejected(self):
        self.launcher.directory.mkdir()
        self.launcher.favorites_path.write_text("[]", encoding="utf-8")
        self.launcher.favorites_path.chmod(0o644)
        with self.assertRaises(PreferenceError):
            self.launcher.list_applications()

    def test_deeply_nested_favorites_json_is_rejected_cleanly(self):
        self.launcher.directory.mkdir()
        self.launcher.favorites_path.write_text("[" * 1200 + "]" * 1200, encoding="utf-8")
        with self.assertRaises(PreferenceError):
            self.launcher.list_applications()

    def test_oversized_favorites_rejected(self):
        self.launcher.directory.mkdir()
        self.launcher.favorites_path.write_text(" " * (32 * 1024 + 1), encoding="utf-8")
        with self.assertRaises(PreferenceError):
            self.launcher.list_applications()

    def test_invalid_catalog_command_is_rejected(self):
        with self.assertRaises(ValueError):
            LauncherService({"org.nexus.Bad": ("relative-command",)}, self.temporary.name)
        with self.assertRaises(ValueError):
            LauncherService({"org.nexus.Bad": ("/usr/bin/true", 3)}, self.temporary.name)

    def test_unhashable_favorite_id_is_rejected_cleanly(self):
        with self.assertRaises(ValueError):
            self.launcher.set_favorite([], True)

    def test_oversized_favorites_are_rejected_before_creating_config(self):
        applications = {
            f"{index:03d}" + ("x" * 125): ("/usr/bin/true",)
            for index in range(300)
        }
        launcher = LauncherService(applications, Path(self.temporary.name) / "not-created")
        with self.assertRaisesRegex(PreferenceError, "exceed the safety limit"):
            launcher._write_favorites(set(applications))
        self.assertFalse(launcher.config_home.exists())

    def test_favorites_growth_after_stat_is_still_bounded(self):
        self.launcher.directory.mkdir()
        self.launcher.favorites_path.write_text("[]" + (" " * (32 * 1024)), encoding="utf-8")
        with self.assertRaises(PreferenceError):
            self.launcher.list_applications()


if __name__ == "__main__":
    unittest.main()
