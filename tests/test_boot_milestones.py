from __future__ import annotations

import importlib.util
import json
import pathlib
import tempfile
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "scripts"


def load_script(filename: str):
    path = SCRIPTS / filename
    spec = importlib.util.spec_from_file_location(
        filename.replace("-", "_").removesuffix(".py"), path
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


milestones = load_script("verify-boot-milestones.py")

# The verifier orders display-manager before graphical-target because systemd
# only completes graphical.target once the display manager is active.
GOOD_LOG = """\
[    0.000000] Linux version 6.12.57-amd64 (debian-kernel@lists.debian.org)
[    0.412345] Begin: Running /scripts/live-premount ... done.
[    1.500000] systemd[1]: Detected architecture x86-64.
[    9.700000] sddm[812]: Starting up SDDM 0.21.0
[   12.300000] systemd[1]: Reached target Graphical Interface.
[   18.900000] startplasma-wayland[1024]: Starting Plasma session
[   24.500000] plasmashell[1200]: Loading shell
"""


class MilestoneTestCase(unittest.TestCase):
    def setUp(self) -> None:
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = pathlib.Path(workspace.name)
        self.log = self.root / "serial.log"
        self.output = self.root / "out" / "BOOT-MILESTONES.json"

    def write_log(self, text: str) -> None:
        self.log.write_text(text, encoding="utf-8")

    def run_verifier(self, *extra: str) -> int:
        return milestones.main(
            [str(self.log), "--output", str(self.output), *extra]
        )

    def document(self) -> dict:
        return json.loads(self.output.read_text(encoding="utf-8"))


class MilestoneEvidenceTests(MilestoneTestCase):
    def test_complete_log_matches_every_milestone_in_order(self) -> None:
        self.write_log(GOOD_LOG)

        self.assertEqual(self.run_verifier("--strict"), 0)

        document = self.document()
        self.assertEqual(document["schema_version"], 1)
        self.assertEqual(document["missing_required"], [])
        self.assertEqual(document["order_violations"], [])
        statuses = {entry["name"]: entry["status"] for entry in document["milestones"]}
        self.assertEqual(set(statuses.values()), {"matched"})
        kernel = document["milestones"][0]
        self.assertEqual(kernel["kernel_time"], 0.0)
        self.assertIn("Linux version 6.12.57-amd64", kernel["excerpt"])
        session = next(
            entry for entry in document["milestones"] if entry["name"] == "desktop-session"
        )
        self.assertEqual(session["line"], 6)
        self.assertEqual(session["kernel_time"], 18.9)

    def test_log_digest_and_size_are_recorded(self) -> None:
        self.write_log(GOOD_LOG)

        self.assertEqual(self.run_verifier(), 0)

        log = self.document()["log"]
        self.assertEqual(log["path"], "serial.log")
        self.assertEqual(log["bytes"], len(GOOD_LOG.encode("utf-8")))
        import hashlib

        self.assertEqual(
            log["sha256"], hashlib.sha256(GOOD_LOG.encode("utf-8")).hexdigest()
        )

    def test_firmware_only_log_reports_missing_milestones(self) -> None:
        self.write_log("BdsDxe: loading Boot0001 from VenHw(99)\n")

        self.assertEqual(self.run_verifier(), 0)

        document = self.document()
        self.assertEqual(
            document["missing_required"],
            [
                "kernel",
                "live-initramfs",
                "systemd",
                "display-manager",
                "graphical-target",
                "desktop-session",
            ],
        )
        with self.assertRaises(SystemExit):
            self.run_verifier("--strict")

    def test_missing_display_manager_fails_strict_boot_to_desktop(self) -> None:
        self.write_log(GOOD_LOG.replace("sddm[812]: Starting up SDDM 0.21.0", "greeter[812]: idle"))

        self.assertEqual(self.run_verifier(), 0)
        self.assertEqual(self.document()["missing_required"], ["display-manager"])

        with self.assertRaises(SystemExit):
            self.run_verifier("--strict")

    # graphical.target is reached before SDDM starts here, so the time-based
    # check flags graphical-target, and the untimestamped first line then
    # violates the line-order fallback for desktop-session.
    def test_order_violation_is_reported(self) -> None:
        self.write_log(
            "\n".join(
                (
                    "startplasma-wayland[1024]: Starting Plasma session",
                    "[    0.000000] Linux version 6.12.57-amd64 (debian-kernel)",
                    "[    0.412345] Begin: Running /scripts/live-premount ... done.",
                    "[    1.500000] systemd[1]: Detected architecture x86-64.",
                    "[    9.700000] systemd[1]: Reached target Graphical Interface.",
                    "[   12.300000] sddm[812]: Starting up SDDM 0.21.0",
                )
            )
        )

        self.assertEqual(self.run_verifier(), 0)

        violations = self.document()["order_violations"]
        self.assertEqual(len(violations), 2)
        self.assertIn("graphical-target", violations[0])
        self.assertIn("desktop-session", violations[1])

        with self.assertRaises(SystemExit):
            self.run_verifier("--strict")

    def test_optional_milestone_does_not_fail_strict(self) -> None:
        self.write_log(GOOD_LOG.replace("plasmashell[1200]: Loading shell", ""))

        self.assertEqual(self.run_verifier("--strict"), 0)

        shell = next(
            entry for entry in self.document()["milestones"] if entry["name"] == "desktop-shell"
        )
        self.assertEqual(shell["status"], "missing")
        self.assertFalse(shell["required"])

    def test_allow_missing_demotes_a_required_milestone(self) -> None:
        self.write_log(GOOD_LOG.replace("sddm[812]: Starting up SDDM 0.21.0", "greeter[812]: idle"))

        with self.assertRaises(SystemExit):
            self.run_verifier("--strict")

        self.assertEqual(self.run_verifier("--strict", "--allow-missing", "display-manager"), 0)

        display_manager = next(
            entry
            for entry in self.document()["milestones"]
            if entry["name"] == "display-manager"
        )
        self.assertEqual(display_manager["status"], "missing")
        self.assertFalse(display_manager["required"])

    def test_unknown_allowed_milestone_fails(self) -> None:
        self.write_log(GOOD_LOG)

        with self.assertRaises(SystemExit):
            self.run_verifier("--allow-missing", "not-a-milestone")

    def test_empty_log_fails_strict_and_reports_every_milestone(self) -> None:
        self.write_log("")

        self.assertEqual(self.run_verifier(), 0)
        self.assertEqual(len(self.document()["missing_required"]), 6)

        with self.assertRaises(SystemExit):
            self.run_verifier("--strict")

    def test_missing_log_file_fails(self) -> None:
        with self.assertRaises(SystemExit):
            self.run_verifier()

    def test_evidence_is_deterministic(self) -> None:
        self.write_log(GOOD_LOG)

        self.assertEqual(self.run_verifier("--label", "qemu-uefi"), 0)
        first = self.output.read_bytes()
        self.assertEqual(self.run_verifier("--label", "qemu-uefi"), 0)

        self.assertEqual(self.output.read_bytes(), first)


if __name__ == "__main__":
    unittest.main()
