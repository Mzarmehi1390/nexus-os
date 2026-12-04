import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from nexus.desktop.desktop_entries import DesktopApplicationMetadata, load_desktop_metadata
from nexus.desktop.launcher import LauncherService
from nexus.desktop.preferences import PreferenceError


class DesktopEntryMetadataTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name) / "applications"
        self.directory.mkdir(mode=0o755)
        self.directory.chmod(0o755)
        self.apps = {
            "org.example.Editor": ("/usr/bin/editor",),
            "org.example.Terminal": ("/usr/bin/terminal",),
        }

    def write_entry(self, desktop_id, content):
        path = self.directory / f"{desktop_id}.desktop"
        path.write_text(content, encoding="utf-8")
        path.chmod(0o644)
        return path

    def test_reads_metadata_but_ignores_exec_command(self):
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=Code Editor\n"
            "Categories=Development;IDE;\nIcon=accessories-text-editor\n"
            "Exec=sh -c 'touch /tmp/should-not-exist'\n",
        )
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid()
        )
        self.assertEqual(metadata["org.example.Editor"].name, "Code Editor")
        self.assertEqual(metadata["org.example.Editor"].category, "Development")
        self.assertEqual(metadata["org.example.Editor"].icon, "accessories-text-editor")

    def test_display_name_is_single_line_without_damaging_rtl_joiners(self):
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=First\\nSecond\\tCode\n",
        )
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid()
        )
        self.assertEqual(metadata["org.example.Editor"].name, "First Second Code")

        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=می\u200cرود\n",
        )
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid()
        )
        self.assertEqual(metadata["org.example.Editor"].name, "می\u200cرود")

    def test_icon_with_control_characters_is_ignored(self):
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=Code Editor\nIcon=bad\\nicon\n",
        )
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid()
        )
        self.assertEqual(metadata["org.example.Editor"].name, "Code Editor")
        self.assertIsNone(metadata["org.example.Editor"].icon)

    def test_desktop_string_escapes_are_decoded(self):
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=Code\\sEditor\n"
            "Icon=editor\\sicon\n",
        )
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid()
        )
        self.assertEqual(metadata["org.example.Editor"].name, "Code Editor")
        self.assertEqual(metadata["org.example.Editor"].icon, "editor icon")

    def test_nul_byte_in_desktop_entry_is_rejected(self):
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=Safe\x00Unsafe\n",
        )
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid()
        )
        self.assertNotIn("org.example.Editor", metadata)
    def test_invalid_desktop_string_escape_is_not_exposed(self):
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=Bad\\qName\n",
        )
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid()
        )
        self.assertNotIn("org.example.Editor", metadata)
    def test_localized_name_decodes_desktop_string_escapes(self):
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=Default Editor\n"
            "Name[fa]=ویرایشگر\\sکد\n",
        )
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid(), locale_name="fa_IR"
        )
        self.assertEqual(metadata["org.example.Editor"].name, "ویرایشگر کد")

    def test_invalid_icon_escape_does_not_hide_valid_application(self):
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=Code Editor\nIcon=bad\\qicon\n",
        )
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid()
        )
        self.assertEqual(metadata["org.example.Editor"].name, "Code Editor")
        self.assertIsNone(metadata["org.example.Editor"].icon)
    def test_localized_name_prefers_full_locale_then_language_fallback(self):
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=Code Editor\n"
            "Name[fa]=ویرایشگر\nName[fa_IR]=ویرایشگر کد\n"
        )
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid(), locale_name="fa_IR.UTF-8"
        )
        self.assertEqual(metadata["org.example.Editor"].name, "ویرایشگر کد")
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid(), locale_name="fa-IR"
        )
        self.assertEqual(metadata["org.example.Editor"].name, "ویرایشگر کد")
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid(), locale_name="en_US.UTF-8"
        )
        self.assertEqual(metadata["org.example.Editor"].name, "Code Editor")

    def test_localized_name_supports_script_specific_locale_fallback(self):
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=Default Editor\n"
            "Name[az]=Redaktor\nName[az_Arab]=عربى محرر\n"
            "Name[az_Arab_IR]=ویرایشگر عربی\n"
        )
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid(),
            locale_name="az-Arab-IR.UTF-8",
        )
        self.assertEqual(metadata["org.example.Editor"].name, "ویرایشگر عربی")
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid(),
            locale_name="az-Arab-AZ",
        )
        self.assertEqual(metadata["org.example.Editor"].name, "عربى محرر")

    def test_localized_name_falls_back_from_script_to_language(self):
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=Default Editor\n"
            "Name[ku]=Editor bi kurdî\n",
        )
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid(),
            locale_name="ku-Arab-IQ",
        )
        self.assertEqual(metadata["org.example.Editor"].name, "Editor bi kurdî")
    def test_localized_name_honors_posix_modifier_and_fallback(self):
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=Default Editor\n"
            "Name[sr]=Editor na srpskom\nName[sr@latin]=Urednik\n"
            "Name[sr_RS@latin]=Lokalizovani urednik\n",
        )
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid(),
            locale_name="sr_RS.UTF-8@latin",
        )
        self.assertEqual(metadata["org.example.Editor"].name, "Lokalizovani urednik")
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid(),
            locale_name="sr_BA@latin",
        )
        self.assertEqual(metadata["org.example.Editor"].name, "Urednik")

    def test_modifier_locale_fallback_precedes_unmodified_region(self):
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=Default Editor\n"
            "Name[sr_RS]=Serbian regional editor\nName[sr@latin]=Urednik\n",
        )
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid(),
            locale_name="sr_RS.UTF-8@latin",
        )
        self.assertEqual(metadata["org.example.Editor"].name, "Urednik")
    def test_visibility_flags_require_freedesktop_boolean_literals(self):
        for visibility_key in ("Hidden", "NoDisplay"):
            for invalid_value in ("yes", "no", "on", "off", "1", "0", "TRUE", "FALSE", "True", "False"):
                with self.subTest(visibility_key=visibility_key, value=invalid_value):
                    self.write_entry(
                        "org.example.Editor",
                        "[Desktop Entry]\nType=Application\nName=Editor\n"
                        + visibility_key + "=" + invalid_value + "\n",
                    )
                    metadata = load_desktop_metadata(
                        self.apps, [self.directory], trusted_uid=os.getuid()
                    )
                    self.assertNotIn("org.example.Editor", metadata)

    def test_hidden_and_nodisplay_entries_are_not_exposed_by_launcher(self):
        for visibility_key in ("Hidden", "NoDisplay"):
            with self.subTest(visibility_key=visibility_key):
                self.write_entry(
                    "org.example.Editor",
                    "[Desktop Entry]\nType=Application\nName=Secret\n"
                    + visibility_key + "=true\n",
                )
                metadata = load_desktop_metadata(
                    self.apps, [self.directory], trusted_uid=os.getuid()
                )
                self.assertFalse(metadata["org.example.Editor"].visible)
                launcher = LauncherService(
                    self.apps, Path(self.temporary.name) / "config",
                    metadata=metadata,
                )
                self.assertEqual(
                    [entry.desktop_id for entry in launcher.list_applications()],
                    ["org.example.Terminal"],
                )

    def test_local_hidden_entry_suppresses_system_fallback(self):
        local = Path(self.temporary.name) / "local-applications"
        local.mkdir(mode=0o755)
        local.chmod(0o755)
        hidden = local / "org.example.Editor.desktop"
        hidden.write_text(
            "[Desktop Entry]\nType=Application\nName=Hidden Editor\nHidden=true\n",
            encoding="utf-8",
        )
        hidden.chmod(0o644)
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=System Editor\n",
        )

        metadata = load_desktop_metadata(
            self.apps, [local, self.directory], trusted_uid=os.getuid()
        )
        launcher = LauncherService(
            self.apps, Path(self.temporary.name) / "config", metadata=metadata
        )
        self.assertFalse(metadata["org.example.Editor"].visible)
        self.assertEqual(
            [entry.desktop_id for entry in launcher.list_applications()],
            ["org.example.Terminal"],
        )

    def test_nested_desktop_entries_use_freedesktop_desktop_ids(self):
        nested = self.directory / "vendor"
        nested.mkdir(mode=0o755)
        nested.chmod(0o755)
        entry = nested / "Editor.desktop"
        entry.write_text(
            "[Desktop Entry]\nType=Application\nName=Nested Editor\n",
            encoding="utf-8",
        )
        entry.chmod(0o644)
        applications = {
            **self.apps,
            "vendor-Editor": ("/usr/bin/editor",),
        }
        metadata = load_desktop_metadata(
            applications, [self.directory], trusted_uid=os.getuid()
        )
        self.assertEqual(metadata["vendor-Editor"].name, "Nested Editor")

    def test_colliding_flat_and_nested_desktop_ids_are_rejected(self):
        nested = self.directory / "foo"
        nested.mkdir(mode=0o755)
        nested.chmod(0o755)
        nested_entry = nested / "bar.desktop"
        nested_entry.write_text(
            "[Desktop Entry]\nType=Application\nName=Nested Editor\n",
            encoding="utf-8",
        )
        nested_entry.chmod(0o644)
        self.write_entry(
            "foo-bar",
            "[Desktop Entry]\nType=Application\nName=Flat Editor\n",
        )
        applications = {
            **self.apps,
            "foo-bar": ("/usr/bin/editor",),
        }
        metadata = load_desktop_metadata(
            applications, [self.directory], trusted_uid=os.getuid()
        )
        self.assertNotIn("foo-bar", metadata)

    def test_lower_priority_root_collision_does_not_remove_higher_priority_metadata(self):
        local = Path(self.temporary.name) / "local-applications"
        local.mkdir(mode=0o755)
        local.chmod(0o755)
        local_entry = local / "foo-bar.desktop"
        local_entry.write_text(
            "[Desktop Entry]\nType=Application\nName=Local Editor\n",
            encoding="utf-8",
        )
        local_entry.chmod(0o644)

        nested = self.directory / "foo"
        nested.mkdir(mode=0o755)
        nested.chmod(0o755)
        nested_entry = nested / "bar.desktop"
        nested_entry.write_text(
            "[Desktop Entry]\nType=Application\nName=Nested System Editor\n",
            encoding="utf-8",
        )
        nested_entry.chmod(0o644)
        self.write_entry(
            "foo-bar",
            "[Desktop Entry]\nType=Application\nName=Flat System Editor\n",
        )
        applications = {
            **self.apps,
            "foo-bar": ("/usr/bin/editor",),
        }

        metadata = load_desktop_metadata(
            applications, [local, self.directory], trusted_uid=os.getuid()
        )

        self.assertEqual(metadata["foo-bar"].name, "Local Editor")

    def test_higher_priority_root_collision_blocks_system_fallback(self):
        local = Path(self.temporary.name) / "local-applications"
        local.mkdir(mode=0o755)
        local.chmod(0o755)
        nested = local / "foo"
        nested.mkdir(mode=0o755)
        nested.chmod(0o755)
        nested_entry = nested / "bar.desktop"
        nested_entry.write_text(
            "[Desktop Entry]\nType=Application\nName=Ambiguous Local Editor\n",
            encoding="utf-8",
        )
        nested_entry.chmod(0o644)
        flat_entry = local / "foo-bar.desktop"
        flat_entry.write_text(
            "[Desktop Entry]\nType=Application\nName=Other Local Editor\n",
            encoding="utf-8",
        )
        flat_entry.chmod(0o644)
        self.write_entry(
            "foo-bar",
            "[Desktop Entry]\nType=Application\nName=System Fallback Editor\n",
        )
        applications = {
            **self.apps,
            "foo-bar": ("/usr/bin/editor",),
        }

        metadata = load_desktop_metadata(
            applications, [local, self.directory], trusted_uid=os.getuid()
        )

        self.assertNotIn("foo-bar", metadata)

    def test_untrusted_nested_application_directory_is_not_scanned(self):
        nested = self.directory / "untrusted"
        nested.mkdir(mode=0o777)
        nested.chmod(0o777)
        entry = nested / "Editor.desktop"
        entry.write_text(
            "[Desktop Entry]\nType=Application\nName=Untrusted Editor\n",
            encoding="utf-8",
        )
        entry.chmod(0o644)
        applications = {
            **self.apps,
            "untrusted-Editor": ("/usr/bin/editor",),
        }
        metadata = load_desktop_metadata(
            applications, [self.directory], trusted_uid=os.getuid()
        )
        self.assertNotIn("untrusted-Editor", metadata)

    def test_nested_directory_swap_to_symlink_is_not_scanned(self):
        nested = self.directory / "vendor"
        nested.mkdir(mode=0o755)
        nested.chmod(0o755)
        entry = nested / "Editor.desktop"
        entry.write_text(
            "[Desktop Entry]\nType=Application\nName=Nested Editor\n",
            encoding="utf-8",
        )
        entry.chmod(0o644)
        outside = Path(self.temporary.name) / "outside"
        outside.mkdir(mode=0o755)
        outside.chmod(0o755)
        outside_entry = outside / "Editor.desktop"
        outside_entry.write_text(
            "[Desktop Entry]\nType=Application\nName=Redirected Editor\n",
            encoding="utf-8",
        )
        outside_entry.chmod(0o644)
        moved = Path(self.temporary.name) / "moved-vendor"
        real_open = os.open
        swapped = False

        def swap_before_open(path, flags, *args, **kwargs):
            nonlocal swapped
            if path == "vendor" and kwargs.get("dir_fd") is not None and not swapped:
                nested.rename(moved)
                nested.symlink_to(outside, target_is_directory=True)
                swapped = True
            return real_open(path, flags, *args, **kwargs)

        applications = {
            **self.apps,
            "vendor-Editor": ("/usr/bin/editor",),
        }
        with patch("nexus.desktop.desktop_entries.os.open", side_effect=swap_before_open):
            metadata = load_desktop_metadata(
                applications, [self.directory], trusted_uid=os.getuid()
            )

        self.assertTrue(swapped)
        self.assertNotIn("vendor-Editor", metadata)
        self.assertTrue((moved / "Editor.desktop").is_file())

    def test_desktop_file_swap_to_symlink_is_not_read(self):
        original = self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=Trusted Editor\n",
        )
        outside = Path(self.temporary.name) / "outside.desktop"
        outside.write_text(
            "[Desktop Entry]\nType=Application\nName=Redirected Editor\n",
            encoding="utf-8",
        )
        outside.chmod(0o644)
        moved = Path(self.temporary.name) / "moved-editor.desktop"
        real_open = os.open
        swapped = False

        def swap_before_open(path, flags, *args, **kwargs):
            nonlocal swapped
            if (
                path == "org.example.Editor.desktop"
                and kwargs.get("dir_fd") is not None
                and not swapped
            ):
                original.rename(moved)
                original.symlink_to(outside)
                swapped = True
            return real_open(path, flags, *args, **kwargs)

        with patch("nexus.desktop.desktop_entries.os.open", side_effect=swap_before_open):
            metadata = load_desktop_metadata(
                self.apps, [self.directory], trusted_uid=os.getuid()
            )

        self.assertTrue(swapped)
        self.assertNotIn("org.example.Editor", metadata)
        self.assertTrue(moved.is_file())

    def test_nested_scan_stops_at_configured_depth_limit(self):
        top_level = self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=Top Level Editor\n",
        )
        nested = self.directory / "vendor"
        nested.mkdir(mode=0o755)
        nested.chmod(0o755)
        nested_entry = nested / "Editor.desktop"
        nested_entry.write_text(
            "[Desktop Entry]\nType=Application\nName=Nested Editor\n",
            encoding="utf-8",
        )
        nested_entry.chmod(0o644)
        applications = {
            **self.apps,
            "vendor-Editor": ("/usr/bin/editor",),
        }

        with patch("nexus.desktop.desktop_entries._MAX_DIRECTORY_DEPTH", 0):
            metadata = load_desktop_metadata(
                applications, [self.directory], trusted_uid=os.getuid()
            )

        self.assertIn("org.example.Editor", metadata)
        self.assertEqual(metadata["org.example.Editor"].name, "Top Level Editor")
        self.assertNotIn("vendor-Editor", metadata)

    def test_scan_stops_enumerating_as_soon_as_entry_limit_is_exceeded(self):
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=Editor\n",
        )
        self.write_entry(
            "org.example.Terminal",
            "[Desktop Entry]\nType=Application\nName=Terminal\n",
        )
        real_scandir = os.scandir
        observed = []

        class CountingScandir:
            def __init__(self, directory_fd):
                self.entries = real_scandir(directory_fd)

            def __enter__(self):
                return self

            def __exit__(self, *exc_info):
                self.entries.close()

            def __iter__(self):
                for entry in self.entries:
                    observed.append(entry.name)
                    yield entry

        with patch("nexus.desktop.desktop_entries._MAX_DESKTOP_ENTRIES", 1):
            with patch(
                "nexus.desktop.desktop_entries.os.scandir",
                side_effect=CountingScandir,
            ):
                with self.assertRaises(PreferenceError):
                    load_desktop_metadata(
                        self.apps, [self.directory], trusted_uid=os.getuid()
                    )

        self.assertEqual(len(observed), 2)

    def test_scan_entry_limit_is_shared_across_application_roots(self):
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\\nType=Application\\nName=Editor\\n",
        )
        second_root = Path(self.temporary.name) / "second-applications"
        second_root.mkdir(mode=0o755)
        second_root.chmod(0o755)
        second_entry = second_root / "org.example.Terminal.desktop"
        second_entry.write_text(
            "[Desktop Entry]\\nType=Application\\nName=Terminal\\n",
            encoding="utf-8",
        )
        second_entry.chmod(0o644)

        with patch("nexus.desktop.desktop_entries._MAX_DESKTOP_ENTRIES", 1):
            with self.assertRaises(PreferenceError):
                load_desktop_metadata(
                    self.apps, [self.directory, second_root],
                    trusted_uid=os.getuid(),
                )

    def test_scan_fails_closed_when_entry_count_limit_is_exceeded(self):
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=Editor\n",
        )
        self.write_entry(
            "org.example.Terminal",
            "[Desktop Entry]\nType=Application\nName=Terminal\n",
        )

        with patch("nexus.desktop.desktop_entries._MAX_DESKTOP_ENTRIES", 1):
            with self.assertRaises(PreferenceError):
                load_desktop_metadata(
                    self.apps, [self.directory], trusted_uid=os.getuid()
                )

    def test_symlinked_nested_application_directory_is_not_scanned(self):
        outside = Path(self.temporary.name) / "outside"
        outside.mkdir(mode=0o755)
        outside.chmod(0o755)
        entry = outside / "Editor.desktop"
        entry.write_text(
            "[Desktop Entry]\nType=Application\nName=Linked Editor\n",
            encoding="utf-8",
        )
        entry.chmod(0o644)
        (self.directory / "linked").symlink_to(outside, target_is_directory=True)
        applications = {
            **self.apps,
            "linked-Editor": ("/usr/bin/editor",),
        }
        metadata = load_desktop_metadata(
            applications, [self.directory], trusted_uid=os.getuid()
        )
        self.assertNotIn("linked-Editor", metadata)

    def test_symlinked_desktop_file_is_not_read(self):
        outside = Path(self.temporary.name) / "outside.desktop"
        outside.write_text(
            "[Desktop Entry]\nType=Application\nName=Linked Editor\n",
            encoding="utf-8",
        )
        outside.chmod(0o644)
        (self.directory / "org.example.Editor.desktop").symlink_to(outside)
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid()
        )
        self.assertNotIn("org.example.Editor", metadata)

    def test_symlinked_parent_of_application_root_is_rejected(self):
        real_parent = Path(self.temporary.name) / "real-parent"
        real_parent.mkdir(mode=0o755)
        real_parent.chmod(0o755)
        real_root = real_parent / "applications"
        real_root.mkdir(mode=0o755)
        real_root.chmod(0o755)
        linked_parent = Path(self.temporary.name) / "linked-parent"
        linked_parent.symlink_to(real_parent, target_is_directory=True)
        with self.assertRaises(PreferenceError):
            load_desktop_metadata(
                self.apps, [linked_parent / "applications"], trusted_uid=os.getuid()
            )

    def test_symlinked_application_root_is_rejected(self):
        real_root = Path(self.temporary.name) / "real-applications"
        real_root.mkdir(mode=0o755)
        real_root.chmod(0o755)
        linked_root = Path(self.temporary.name) / "linked-applications"
        linked_root.symlink_to(real_root, target_is_directory=True)
        with self.assertRaises(PreferenceError):
            load_desktop_metadata(
                self.apps, [linked_root], trusted_uid=os.getuid()
            )

    def test_non_application_entries_are_skipped(self):
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Link\nName=Web Link\n",
        )
        self.assertEqual(
            load_desktop_metadata(self.apps, [self.directory], trusted_uid=os.getuid()), {}
        )

    def test_untrusted_or_unlisted_desktop_ids_are_not_exposed(self):
        self.write_entry(
            "org.other.Untrusted",
            "[Desktop Entry]\nType=Application\nName=Other\n",
        )
        self.assertEqual(
            load_desktop_metadata(self.apps, [self.directory], trusted_uid=os.getuid()), {}
        )

    def test_rejects_untrusted_directory(self):
        self.directory.chmod(0o777)
        with self.assertRaises(PreferenceError):
            load_desktop_metadata(self.apps, [self.directory], trusted_uid=os.getuid())

    def test_oversized_file_is_ignored(self):
        path = self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=" + ("x" * (65 * 1024)) + "\n",
        )
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid()
        )
        self.assertNotIn("org.example.Editor", metadata)

    def test_launcher_uses_metadata_name_and_icon(self):
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=Code Editor\nIcon=editor\n",
        )
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid()
        )
        launcher = LauncherService(
            self.apps, Path(self.temporary.name) / "config", metadata=metadata
        )
        entry = launcher.list_applications()[0]
        self.assertEqual(entry.name, "Code Editor")
        self.assertEqual(entry.icon, "editor")


    def test_local_desktop_entry_metadata_takes_precedence(self):
        local = Path(self.temporary.name) / "local-applications"
        local.mkdir(mode=0o755)
        local.chmod(0o755)
        content = "[Desktop Entry]\nType=Application\nName=Local Editor\nIcon=local-editor\n"
        (local / "org.example.Editor.desktop").write_text(content, encoding="utf-8")
        (local / "org.example.Editor.desktop").chmod(0o644)
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=System Editor\nIcon=system-editor\n",
        )
        metadata = load_desktop_metadata(
            self.apps, [local, self.directory], trusted_uid=os.getuid()
        )
        self.assertEqual(metadata["org.example.Editor"].name, "Local Editor")
        self.assertEqual(metadata["org.example.Editor"].icon, "local-editor")

    def test_launcher_search_uses_localized_desktop_name(self):
        metadata = {
            "org.example.Editor": DesktopApplicationMetadata(
                name="ویرایشگر کد", category="Development"
            ),
        }
        launcher = LauncherService(
            self.apps, Path(self.temporary.name) / "config", metadata=metadata
        )
        localized_results = launcher.list_applications("ویرایشگر")
        self.assertEqual(
            [entry.desktop_id for entry in localized_results], ["org.example.Editor"]
        )
        self.assertEqual(localized_results[0].name, "ویرایشگر کد")
        self.assertEqual(launcher.list_applications("Code Editor"), [])

    def test_invalid_localized_name_falls_back_to_less_specific_translation(self):
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=Default Editor\n"
            "Name[fa]=ویرایشگر\nName[fa_IR]=Bad\\\\qName\n",
        )
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid(),
            locale_name="fa_IR.UTF-8",
        )
        self.assertEqual(metadata["org.example.Editor"].name, "ویرایشگر")

    def test_invalid_localized_name_falls_back_to_base_name(self):
        self.write_entry(
            "org.example.Editor",
            "[Desktop Entry]\nType=Application\nName=Default Editor\n"
            "Name[fa_IR]=Bad\\\\qName\n",
        )
        metadata = load_desktop_metadata(
            self.apps, [self.directory], trusted_uid=os.getuid(),
            locale_name="fa_IR.UTF-8",
        )
        self.assertEqual(metadata["org.example.Editor"].name, "Default Editor")

if __name__ == "__main__":
    unittest.main()
