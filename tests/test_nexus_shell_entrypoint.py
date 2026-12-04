import contextlib
import importlib.util
import io
import os
import subprocess
import unittest
from pathlib import Path
from unittest import mock


ENTRYPOINT = (
    Path(__file__).parents[1]
    / "profiles/labwc/includes.chroot/usr/lib/nexus-shell/nexus-shell.py"
)
SPEC = importlib.util.spec_from_file_location("nexus_shell_entrypoint", ENTRYPOINT)
nexus_shell = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(nexus_shell)


class NexusShellEntrypointTests(unittest.TestCase):
    def test_launcher_starts_the_first_party_python_application(self):
        completed = subprocess.CompletedProcess(args=[], returncode=0)
        with (
            mock.patch.object(nexus_shell.os.path, "isfile", return_value=True),
            mock.patch.object(nexus_shell.subprocess, "run", return_value=completed) as run,
        ):
            self.assertEqual(nexus_shell.run_launcher(), 0)
        run.assert_called_once_with(
            ["/usr/bin/python3", "/usr/lib/nexus-shell/nexus-launcher.py"],
            check=False,
            stdin=subprocess.DEVNULL,
        )

    def test_launcher_reports_missing_first_party_application(self):
        stderr = io.StringIO()
        with (
            mock.patch.object(nexus_shell.os.path, "isfile", return_value=False),
            contextlib.redirect_stderr(stderr),
        ):
            self.assertEqual(nexus_shell.run_launcher(), 127)
        self.assertIn("Nexus graphical launcher is not installed", stderr.getvalue())

    def test_launcher_reports_start_failure(self):
        stderr = io.StringIO()
        with (
            mock.patch.object(nexus_shell.os.path, "isfile", return_value=True),
            mock.patch.object(nexus_shell.subprocess, "run", side_effect=OSError("blocked")),
            contextlib.redirect_stderr(stderr),
        ):
            self.assertEqual(nexus_shell.run_launcher(), 126)
        self.assertIn("Unable to start Nexus launcher", stderr.getvalue())

    def test_session_info_is_json_and_does_not_expose_display_values(self):
        stdout = io.StringIO()
        env = {
            "XDG_CURRENT_DESKTOP": "Nexus",
            "XDG_SESSION_TYPE": "wayland",
            "WAYLAND_DISPLAY": "wayland-7",
            "DISPLAY": ":8",
            "XDG_SESSION_DESKTOP": "labwc",
            "DBUS_SESSION_BUS_ADDRESS": "unix:path=/run/user/1000/bus",
            "XDG_RUNTIME_DIR": "/run/user/1000",
        }
        with (
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch.object(nexus_shell.os.path, "isdir", return_value=True),
            contextlib.redirect_stdout(stdout),
        ):
            self.assertEqual(nexus_shell.session_info(), 0)
        import json
        result = json.loads(stdout.getvalue())
        self.assertEqual(result["desktop"], "Nexus")
        self.assertEqual(result["session_type"], "wayland")
        self.assertTrue(result["wayland_display"])
        self.assertTrue(result["display"])
        self.assertEqual(result["desktop_session"], "labwc")
        self.assertTrue(result["session_bus"])
        self.assertTrue(result["runtime_dir_available"])
        self.assertNotIn("wayland-7", stdout.getvalue())
        self.assertNotIn(":8", stdout.getvalue())
        self.assertNotIn("/run/user/1000", stdout.getvalue())
        self.assertNotIn("unix:path=", stdout.getvalue())


if __name__ == "__main__":
    unittest.main()
