from __future__ import annotations

import json
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).parents[1]
WAYBAR_PATH = (
    ROOT
    / "profiles/labwc/includes.chroot/etc/skel/.config/waybar/config"
)


class WaybarWorkspaceConfigTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads(WAYBAR_PATH.read_text(encoding="utf-8"))

    def test_each_waybar_module_is_assigned_to_only_one_bar_position(self):
        positions = [
            module
            for position in ("modules-left", "modules-center", "modules-right")
            for module in self.config[position]
        ]
        self.assertEqual(len(positions), len(set(positions)))

    def test_one_waybar_session_process_is_configured_for_output_managed_bars(self):
        autostart = (ROOT / "profiles/labwc/includes.chroot/etc/skel/.config/labwc/autostart").read_text(encoding="utf-8")
        launches = [line.strip() for line in autostart.splitlines() if line.strip() == "waybar &"]
        self.assertEqual(len(launches), 1)

    def test_workspace_and_taskbar_modules_are_enabled_together(self):
        modules = self.config["modules-left"]
        self.assertIn("wlr/workspaces", modules)
        self.assertIn("wlr/taskbar", modules)
        self.assertLess(modules.index("wlr/workspaces"), modules.index("wlr/taskbar"))

    def test_workspace_and_taskbar_use_distinct_output_policies(self):
        self.assertTrue(self.config["wlr/workspaces"]["all-outputs"])
        self.assertFalse(self.config["wlr/taskbar"]["all-outputs"])

    def test_workspace_module_matches_labwc_named_workspaces(self):
        workspaces = self.config["wlr/workspaces"]
        self.assertEqual(workspaces["format"], "{icon} {name}")
        self.assertEqual(workspaces["format-icons"]["active"], "●")
        self.assertEqual(workspaces["format-icons"]["default"], "○")
        self.assertEqual(workspaces["on-click"], "activate")
        self.assertTrue(workspaces["sort-by-number"])
        self.assertTrue(workspaces["all-outputs"])

    def test_taskbar_exposes_window_titles_and_activates_clicked_windows(self):
        taskbar = self.config["wlr/taskbar"]
        self.assertEqual(taskbar["format"], "{icon}")
        self.assertEqual(taskbar["tooltip-format"], "{title}")
        self.assertEqual(taskbar["on-click"], "activate")
        self.assertTrue(taskbar["active-first"])
        self.assertFalse(taskbar["all-outputs"])
        self.assertTrue(taskbar["bar-css-states"])
        self.assertEqual(taskbar["on-click-middle"], "minimize-raise")
        self.assertEqual(taskbar["icon-size"], 16)

    def test_labwc_workspace_names_match_waybar_workspace_support(self):
        labwc_path = ROOT / "profiles/labwc/includes.chroot/etc/skel/.config/labwc/rc.xml"
        root = ET.fromstring(labwc_path.read_text(encoding="utf-8"))
        names = [node.text for node in root.findall("./desktops/names/name")]
        self.assertEqual(names, [f"Workspace {number}" for number in range(1, 5)])
        keybinds = {node.attrib["key"]: node for node in root.findall("./keyboard/keybind")}
        for number in range(1, 5):
            self.assertEqual(
                keybinds[f"W-{number}"].find("action").attrib["name"],
                "GoToDesktop",
            )
            send_action = keybinds[f"W-S-{number}"].find("action")
            self.assertEqual(send_action.attrib["name"], "SendToDesktop")
            self.assertEqual(send_action.attrib["follow"], "no")
    def test_multi_monitor_manual_acceptance_covers_output_and_hotplug_behavior(self):
        smoke = (ROOT / "docs/VM_SMOKE_TEST.md").read_text(encoding="utf-8")
        for requirement in (
            "Waybar appears on each active output",
            "taskbar on each output",
            "`Super+Alt+Left/Right/Up/Down`",
            "Disconnect or disable one output",
            "Reconnect the output",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, smoke)

    def test_minimized_windows_have_a_distinct_visual_state(self):
        css = (ROOT / "profiles/labwc/includes.chroot/etc/skel/.config/waybar/style.css").read_text(encoding="utf-8")
        self.assertIn("#taskbar button.minimized", css)
        self.assertIn("opacity: 0.55", css)
        self.assertIn("#taskbar button.minimized:hover", css)
        self.assertIn("opacity: 1", css)
        self.assertIn("window#waybar.toplevel-minimized", css)


if __name__ == "__main__":
    unittest.main()
