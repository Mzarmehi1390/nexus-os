from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.prepare_desktop_profile import ProfileError, prepare_profile, read_manifest


class DesktopProfilePreparationTests(unittest.TestCase):
    def make_repo(self, root: Path, manifest: str = "base-package\ncompositor-package\n") -> Path:
        root.mkdir(parents=True)
        (root / "auto").mkdir()
        (root / "auto" / "config").write_text("#!/bin/sh\n", encoding="utf-8")
        (root / "config" / "package-lists").mkdir(parents=True)
        (root / "config" / "package-lists" / "nexus.list.chroot").write_text(
            "xfce4\nlightdm\n", encoding="utf-8"
        )
        (root / "config" / "includes.chroot").mkdir()
        (root / "config" / "includes.chroot" / "marker").write_text("shared\n", encoding="utf-8")
        (root / "scripts").mkdir()
        (root / "scripts" / "build-iso.sh").write_text("#!/bin/sh\n", encoding="utf-8")
        (root / "nexus" / "desktop").mkdir(parents=True)
        (root / "nexus" / "__init__.py").write_text('"""Nexus."""\n', encoding="utf-8")
        (root / "nexus" / "desktop" / "__init__.py").write_text('"""Desktop."""\n', encoding="utf-8")
        (root / "nexus" / "desktop" / "canonical.py").write_text("VALUE = 42\n", encoding="utf-8")
        (root / "profiles" / "labwc" / "includes.chroot").mkdir(parents=True)
        (root / "profiles" / "labwc" / "includes.chroot" / "profile-marker").write_text(
            "labwc\n", encoding="utf-8"
        )
        autostart = root / "profiles" / "labwc" / "includes.chroot" / "etc" / "skel" / ".config" / "labwc" / "autostart"
        autostart.parent.mkdir(parents=True)
        autostart.write_text("#!/bin/sh\n", encoding="utf-8")
        (root / "profiles" / "labwc" / "packages.list.chroot").write_text(manifest, encoding="utf-8")
        return root

    def test_stages_only_one_candidate_package_list_and_preserves_base(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self.make_repo(Path(temp) / "repo")
            original = (root / "config/package-lists/nexus.list.chroot").read_bytes()
            output = Path(temp) / "staged-labwc"
            prepare_profile(root, "labwc", output)
            lists = sorted(p.name for p in (output / "config/package-lists").iterdir())
            self.assertEqual(lists, ["nexus-labwc.list.chroot"])
            self.assertEqual((root / "config/package-lists/nexus.list.chroot").read_bytes(), original)
            self.assertEqual((output / "NEXUS_BUILD_PROFILE").read_text(), "labwc\n")
            self.assertTrue((output / "config/includes.chroot/marker").is_file())
            self.assertEqual(
                (output / "config/includes.chroot/profile-marker").read_text(), "labwc\n"
            )
            autostart = output / "config/includes.chroot/etc/skel/.config/labwc/autostart"
            self.assertTrue(autostart.stat().st_mode & 0o111)
            self.assertTrue((output / "scripts/build-iso.sh").is_file())
            canonical = output / "config/includes.chroot/usr/lib/python3/dist-packages/nexus"
            self.assertEqual((canonical / "desktop/canonical.py").read_text(), "VALUE = 42\n")
            self.assertFalse((root / "config/includes.chroot/profile-marker").exists())

    def test_rejects_profile_overlay_shadowing_canonical_package(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self.make_repo(Path(temp) / "repo")
            shadow = root / "profiles/labwc/includes.chroot/usr/lib/python3/dist-packages/nexus"
            shadow.mkdir(parents=True)
            with self.assertRaises(ProfileError):
                prepare_profile(root, "labwc", Path(temp) / "out")

    def test_rejects_output_inside_repository(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self.make_repo(Path(temp) / "repo")
            with self.assertRaises(ProfileError):
                prepare_profile(root, "labwc", root / "build")

    def test_rejects_nonempty_output(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self.make_repo(Path(temp) / "repo")
            output = Path(temp) / "out"
            output.mkdir()
            (output / "keep").write_text("x")
            with self.assertRaises(ProfileError):
                prepare_profile(root, "labwc", output)

    def test_rejects_invalid_or_duplicate_manifest_entries(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "packages.list.chroot"
            path.write_text("valid-package\nvalid-package\n")
            with self.assertRaises(ProfileError):
                read_manifest(path)
            path.write_text("../escape\n")
            with self.assertRaises(ProfileError):
                read_manifest(path)

    def test_rejects_empty_manifest_and_invalid_profile_name(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self.make_repo(Path(temp) / "repo", "# comments only\n")
            with self.assertRaises(ProfileError):
                prepare_profile(root, "labwc", Path(temp) / "out")
            with self.assertRaises(ProfileError):
                prepare_profile(root, "../labwc", Path(temp) / "out2")


if __name__ == "__main__":
    unittest.main()
