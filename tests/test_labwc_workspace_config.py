from __future__ import annotations

import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).parents[1]
RC_PATH = (
    ROOT / "profiles/labwc/includes.chroot/etc/skel/.config/labwc/rc.xml"
)


class LabwcWorkspaceConfigTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = ET.parse(RC_PATH).getroot()

    def test_every_keyboard_binding_has_one_key_and_one_action(self):
        for binding in self.root.findall("./keyboard/keybind"):
            with self.subTest(binding=binding.attrib):
                self.assertTrue(binding.attrib.get("key"))
                self.assertEqual(len(binding.findall("./action")), 1)

    def test_keyboard_bindings_do_not_reuse_a_shortcut(self):
        keys = [node.attrib["key"] for node in self.root.findall("./keyboard/keybind")]
        self.assertEqual(len(keys), len(set(keys)))

    def test_four_named_workspaces_are_declared_in_order(self):
        names = [node.text for node in self.root.findall("./desktops/names/name")]
        self.assertEqual(
            names,
            ["Workspace 1", "Workspace 2", "Workspace 3", "Workspace 4"],
        )

    def test_super_number_switches_to_each_workspace(self):
        for number in range(1, 5):
            with self.subTest(workspace=number):
                action = self.root.find(
                    f"./keyboard/keybind[@key='W-{number}']/action"
                )
                self.assertIsNotNone(action)
                self.assertEqual(action.attrib.get("name"), "GoToDesktop")
                self.assertEqual(action.attrib.get("to"), str(number))
                self.assertEqual(action.attrib.get("wrap"), "yes")

    def test_super_shift_number_moves_window_without_switching(self):
        for number in range(1, 5):
            with self.subTest(workspace=number):
                action = self.root.find(
                    f"./keyboard/keybind[@key='W-S-{number}']/action"
                )
                self.assertIsNotNone(action)
                self.assertEqual(action.attrib.get("name"), "SendToDesktop")
                self.assertEqual(action.attrib.get("to"), str(number))
                self.assertEqual(action.attrib.get("follow"), "no")

    def test_super_alt_arrows_move_active_window_between_outputs(self):
        for key, direction in (
            ("W-A-Left", "left"),
            ("W-A-Right", "right"),
            ("W-A-Up", "up"),
            ("W-A-Down", "down"),
        ):
            with self.subTest(key=key):
                action = self.root.find(
                    f"./keyboard/keybind[@key='{key}']/action"
                )
                self.assertIsNotNone(action)
                self.assertEqual(action.attrib.get("name"), "MoveToOutput")
                self.assertEqual(action.attrib.get("direction"), direction)
                self.assertEqual(action.attrib.get("wrap"), "yes")

    def test_output_movement_shortcuts_are_documented(self):
        docs = (ROOT / "docs/NEXUS_DESKTOP_UX.md").read_text(encoding="utf-8")
        for shortcut in (
            "`Super + Alt + Left/Right/Up/Down`",
            "`Ctrl + Super + Left/Right`",
            "`Super + Shift + 1` … `Super + Shift + 4`",
        ):
            with self.subTest(shortcut=shortcut):
                self.assertIn(shortcut, docs)

    def test_control_super_arrows_cycle_workspaces(self):
        for key, direction in (("C-W-Left", "left"), ("C-W-Right", "right")):
            with self.subTest(key=key):
                action = self.root.find(
                    f"./keyboard/keybind[@key='{key}']/action"
                )
                self.assertIsNotNone(action)
                self.assertEqual(action.attrib.get("name"), "GoToDesktop")
                self.assertEqual(action.attrib.get("to"), direction)
                self.assertEqual(action.attrib.get("wrap"), "yes")


if __name__ == "__main__":
    unittest.main()
