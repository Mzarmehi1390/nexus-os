import json
import tempfile
import unittest
from pathlib import Path

from nexus.desktop.preferences import ThemePreferences
from nexus.intelligence.runtime import create_desktop_broker


class DesktopBrokerIntegrationTests(unittest.TestCase):
    def test_theme_action_persists_user_preference(self):
        with tempfile.TemporaryDirectory() as temporary:
            preferences = ThemePreferences(Path(temporary) / "config")
            broker = create_desktop_broker(preferences=preferences)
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

    def test_app_launch_is_not_enabled_without_trusted_catalog(self):
        broker = create_desktop_broker()
        payload = json.dumps({
            "version": 1,
            "action": "app.launch",
            "arguments": {"desktop_id": "org.example.app"},
        })
        with self.assertRaises(ValueError):
            broker.dispatch(payload)


if __name__ == "__main__":
    unittest.main()
