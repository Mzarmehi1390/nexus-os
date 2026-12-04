"""Regression coverage for ambiguous freedesktop desktop-ID path mappings."""

import os
import tempfile
import unittest
from pathlib import Path

from nexus.desktop.desktop_entries import load_desktop_metadata


class DesktopEntryCollisionPathTests(unittest.TestCase):
    def test_all_paths_that_collapse_to_one_desktop_id_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "applications"
            root.mkdir(mode=0o755)
            root.chmod(0o755)

            entries = {
                "foo-bar-baz.desktop": "Flat entry",
                "foo/bar-baz.desktop": "First nested entry",
                "foo-bar/baz.desktop": "Second nested entry",
                "foo/bar/baz.desktop": "Deep nested entry",
                "org.example.Safe.desktop": "Unrelated safe entry",
            }
            for relative_path, display_name in entries.items():
                path = root / relative_path
                path.parent.mkdir(parents=True, exist_ok=True, mode=0o755)
                path.parent.chmod(0o755)
                path.write_text(
                    "[Desktop Entry]\n"
                    "Type=Application\n"
                    f"Name={display_name}\n",
                    encoding="utf-8",
                )
                path.chmod(0o644)

            metadata = load_desktop_metadata(
                {
                    "foo-bar-baz": ("/usr/bin/example",),
                    "org.example.Safe": ("/usr/bin/safe",),
                },
                [root],
                trusted_uid=os.getuid(),
            )

            self.assertNotIn("foo-bar-baz", metadata)
            self.assertEqual(metadata["org.example.Safe"].name, "Unrelated safe entry")


if __name__ == "__main__":
    unittest.main()
