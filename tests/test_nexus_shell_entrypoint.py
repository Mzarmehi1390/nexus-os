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
    def test_launcher_uses_only_the_allowlisted_wofi_arguments(self):
        completed = subprocess.CompletedProcess(args=[], returncode=0)
        with (
            mock.patch.object(nexus_shell.shutil, "which", return_value="/usr/bin/wofi"),
            mock.patch.object(nexus_shell.subprocess, "run", return_value=completed) as run,
        ):
            self.assertEqual(nexus_shell.run_launcher(), 0)
        run.assert_called_once_with(
            ["/usr/bin/wofi", "--show", "drun"],
            check=False,
            stdin=subprocess.DEVNULL,
        )

    def test_launcher_reports_missing_backend(self):
        stderr = io.StringIO()
        with (
            mock.patch.object(nexus_shell.shutil, "which", return_value=None),
            contextlib.redirect_stderr(stderr),
        ):
            self.assertEqual(nexus_shell.run_launcher(), 127)
        self.assertIn("launcher is unavailable", stderr.getvalue())

    def test_launcher_reports_start_failure(self):
        stderr = io.StringIO()
        with (
            mock.patch.object(nexus_shell.shutil, "which", return_value="/usr/bin/wofi"),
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
        }
        with mock.patch.dict(os.environ, env, clear=True), contextlib.redirect_stdout(stdout):
            self.assertEqual(nexus_shell.session_info(), 0)
        import json
        result = json.loads(stdout.getvalue())
        self.assertEqual(result["desktop"], "Nexus")
        self.assertEqual(result["session_type"], "wayland")
        self.assertTrue(result["wayland_display"])
        self.assertTrue(result["display"])
        self.assertNotIn("wayland-7", stdout.getvalue())
        self.assertNotIn(":8", stdout.getvalue())


if __name__ == "__main__":
    unittest.main()
