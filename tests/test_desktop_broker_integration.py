import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from nexus.desktop.preferences import ThemePreferences
from nexus.intelligence.action_broker import ActionError
from nexus.intelligence.runtime import create_desktop_broker


class DesktopBrokerIntegrationTests(unittest.TestCase):
    def test_theme_action_persists_user_preference(self):
        with tempfile.TemporaryDirectory() as temporary:
            preferences = ThemePreferences(Path(temporary) / "config")
            broker = create_desktop_broker(
                preferences=preferences,
                catalog_path=Path(temporary) / "missing.json",
            )
            payload = json.dumps({
                "version": 1,
                "action": "settings.theme.set",
                "arguments": {"theme": "dark"},
            })

            result = broker.dispatch(payload)

            self.assertEqual(result["result"], {
                "theme": "dark",
                "stored": "true",
                "applied": "false",
            })
            self.assertEqual(preferences.get_theme(), "dark")

    def test_missing_catalog_leaves_app_launch_disabled(self):
        with tempfile.TemporaryDirectory() as temporary:
            broker = create_desktop_broker(catalog_path=Path(temporary) / "missing.json")
            payload = json.dumps({
                "version": 1,
                "action": "app.launch",
                "arguments": {"desktop_id": "org.example.app"},
            })
            with self.assertRaises(ValueError):
                broker.dispatch(payload)

    def test_trusted_catalog_is_loaded_and_used_for_launch(self):
        with tempfile.TemporaryDirectory() as temporary:
            catalog = Path(temporary) / "applications.json"
            catalog.write_text(json.dumps({
                "version": 1,
                "applications": {
                    "org.example.app": ["/usr/bin/env", "fixed-argument"]
                },
            }), encoding="utf-8")
            catalog.chmod(0o644)
            broker = create_desktop_broker(
                catalog_path=catalog,
                catalog_uid=os.getuid(),
            )
            payload = json.dumps({
                "version": 1,
                "action": "app.launch",
                "arguments": {"desktop_id": "org.example.app"},
            })

            with patch("nexus.intelligence.action_broker.subprocess.Popen") as popen:
                popen.return_value.pid = 1234
                result = broker.dispatch(payload)

            self.assertEqual(result["result"]["pid"], 1234)
            self.assertEqual(popen.call_args.args[0], ["/usr/bin/env", "fixed-argument"])

    def test_unsafe_catalog_fails_broker_creation(self):
        with tempfile.TemporaryDirectory() as temporary:
            catalog = Path(temporary) / "applications.json"
            catalog.write_text('{"version":1,"applications":{}}', encoding="utf-8")
            catalog.chmod(0o666)
            with self.assertRaises(ActionError):
                create_desktop_broker(catalog_path=catalog, catalog_uid=os.getuid())

    def test_malformed_existing_catalog_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            catalog = Path(temporary) / "applications.json"
            catalog.write_text('{"version":1,"applications":', encoding="utf-8")
            catalog.chmod(0o644)
            with self.assertRaises(ActionError):
                create_desktop_broker(catalog_path=catalog, catalog_uid=os.getuid())

    def test_explicit_application_mapping_is_used_without_reading_catalog(self):
        with tempfile.TemporaryDirectory() as temporary:
            catalog = Path(temporary) / "unsafe.json"
            catalog.write_text("not valid JSON", encoding="utf-8")
            catalog.chmod(0o666)
            broker = create_desktop_broker(
                applications={"org.example.injected": ["/usr/bin/env", "fixed"]},
                catalog_path=catalog,
                catalog_uid=os.getuid(),
            )
            payload = json.dumps({
                "version": 1,
                "action": "app.launch",
                "arguments": {"desktop_id": "org.example.injected"},
            })
            with patch("nexus.intelligence.action_broker.subprocess.Popen") as popen:
                popen.return_value.pid = 5678
                result = broker.dispatch(payload)
            self.assertEqual(result["result"]["pid"], 5678)
            self.assertEqual(popen.call_args.args[0], ["/usr/bin/env", "fixed"])


if __name__ == "__main__":
    unittest.main()
