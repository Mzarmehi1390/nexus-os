import json
import os
import tempfile
import unittest
from pathlib import Path

from nexus.desktop.launcher_runtime import create_system_launcher


class LauncherRuntimeIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        root = Path(self.temporary.name)
        self.catalog = root / "applications.json"
        self.desktop_dir = root / "applications"
        self.desktop_dir.mkdir(mode=0o755)
        self.desktop_dir.chmod(0o755)
        self.catalog.write_text(
            json.dumps({
                "version": 1,
                "applications": {
                    "org.example.Editor": ["/usr/bin/true"],
                },
            }),
            encoding="utf-8",
        )
        self.catalog.chmod(0o644)
        entry = self.desktop_dir / "org.example.Editor.desktop"
        entry.write_text(
            "[Desktop Entry]\nType=Application\nName=Example Code Editor\n"
            "Categories=Development;\nIcon=accessories-text-editor\n"
            "Exec=do-not-use-this-command\n",
            encoding="utf-8",
        )
        entry.chmod(0o644)

    def test_builds_launcher_from_separate_trusted_sources(self):
        launcher = create_system_launcher(
            Path(self.temporary.name) / "config",
            catalog_path=self.catalog,
            application_directories=[self.desktop_dir],
            trusted_uid=os.getuid(),
        )
        entries = launcher.list_applications()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].name, "Example Code Editor")
        self.assertEqual(entries[0].category, "Development")
        self.assertEqual(entries[0].icon, "accessories-text-editor")
        self.assertEqual(entries[0].desktop_id, "org.example.Editor")
        # Categories parsed from .desktop metadata must participate in search.
        matches = launcher.list_applications("development")
        self.assertEqual([item.desktop_id for item in matches], ["org.example.Editor"])
        self.assertEqual(launcher.list_applications("unrelated-category"), [])


if __name__ == "__main__":
    unittest.main()
