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


    def test_display_info_reports_only_sanitized_output_properties(self):
        completed = subprocess.CompletedProcess(args=[], returncode=0, stdout="""DP-1 "Private Monitor Model" (enabled)
  Make: Private Manufacturer
  Model: Private Monitor Model
  Serial: 123456
  Enabled: yes
  Modes:
    1920x1080 px, 60.000000 Hz (current)
  Position: 0, 0
  Transform: normal
  Scale: 1.250000
""", stderr="")
        stdout = io.StringIO()
        with (
            mock.patch.object(nexus_shell, "_run_display_command", return_value=completed) as run,
            contextlib.redirect_stdout(stdout),
        ):
            self.assertEqual(nexus_shell.display_info(), 0)
        run.assert_called_once_with(["/usr/bin/wlr-randr"], timeout=3, max_bytes=262144)
        import json
        result = json.loads(stdout.getvalue())
        self.assertEqual(result["outputs"], [{
            "name": "DP-1", "enabled": True, "current_mode": "1920x1080 px, 60.000000 Hz",
            "position": "0, 0", "transform": "normal", "scale": 1.25,
        }])
        self.assertNotIn("Private", stdout.getvalue())
        self.assertNotIn("123456", stdout.getvalue())

    def test_display_info_omits_malformed_current_modes(self):
        completed = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout="\n".join([
                'DP-1 "Monitor" (enabled)',
                "  Enabled: yes",
                "  Modes:",
                "    1920x1080 px, ... Hz (current)",
                "    1920x1080 px, 0 Hz (current)",
                "    999999x1080 px, 60 Hz (current)",
                "    1920x1080 px, 60.0000000 Hz (current)",
                "    1920x1080 px, 60.000000 Hz (current)",
                "",
            ]),
            stderr="",
        )
        stdout = io.StringIO()
        with (
            mock.patch.object(nexus_shell, "_run_display_command", return_value=completed),
            contextlib.redirect_stdout(stdout),
        ):
            self.assertEqual(nexus_shell.display_info(), 0)
        import json
        self.assertEqual(json.loads(stdout.getvalue())["outputs"], [{
            "name": "DP-1", "enabled": True,
            "current_mode": "1920x1080 px, 60.000000 Hz",
        }])

    def test_display_info_rejects_excessive_output(self):
        completed = subprocess.CompletedProcess(
            args=[], returncode=0, stdout="x" * 262145, stderr=""
        )
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            mock.patch.object(nexus_shell, "_run_display_command", return_value=completed),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            self.assertEqual(nexus_shell.display_info(), 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("excessive output", stderr.getvalue())

    def test_display_info_rejects_oversized_lines(self):
        completed = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout='DP-1 "Monitor" (enabled)\n  ' + ("x" * 4097) + "\n",
            stderr="",
        )
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            mock.patch.object(nexus_shell, "_run_display_command", return_value=completed),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            self.assertEqual(nexus_shell.display_info(), 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("oversized line", stderr.getvalue())

    def test_display_info_rejects_more_than_64_outputs(self):
        output = "".join(
            f"DP-{index} \"Monitor\" (enabled)\n" for index in range(65)
        )
        completed = subprocess.CompletedProcess(
            args=[], returncode=0, stdout=output, stderr=""
        )
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            mock.patch.object(nexus_shell, "_run_display_command", return_value=completed),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            self.assertEqual(nexus_shell.display_info(), 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("too many outputs", stderr.getvalue())

    def test_display_info_handles_missing_utility_and_timeout(self):
        stderr = io.StringIO()
        with (
            mock.patch.object(nexus_shell, "_run_display_command", side_effect=FileNotFoundError),
            contextlib.redirect_stderr(stderr),
        ):
            self.assertEqual(nexus_shell.display_info(), 127)
        self.assertIn("not installed", stderr.getvalue())
        stderr = io.StringIO()
        with (
            mock.patch.object(nexus_shell, "_run_display_command", side_effect=subprocess.TimeoutExpired("wlr-randr", 3)),
            contextlib.redirect_stderr(stderr),
        ):
            self.assertEqual(nexus_shell.display_info(), 124)
        self.assertIn("timed out", stderr.getvalue())

    def test_display_info_ignores_invalid_enabled_values_and_unrecognized_output_names(self):
        completed = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout="""DP-1 "Monitor" (enabled)
  Enabled: maybe
  Position: invalid
HDMI-1 "Another Monitor" (disabled)
  Enabled: no
  Position: 1920, 0
""",
            stderr="",
        )
        stdout = io.StringIO()
        with (
            mock.patch.object(nexus_shell, "_run_display_command", return_value=completed),
            contextlib.redirect_stdout(stdout),
        ):
            self.assertEqual(nexus_shell.display_info(), 0)
        import json
        self.assertEqual(json.loads(stdout.getvalue())["outputs"], [
            {"name": "DP-1"},
            {"name": "HDMI-1", "enabled": False, "position": "1920, 0"},
        ])

    def test_display_info_reports_nonzero_command_exit_without_parsing_partial_output(self):
        completed = subprocess.CompletedProcess(
            args=[], returncode=1,
            stdout='DP-1 (enabled)\n  Enabled: yes\n',
            stderr="private diagnostic details",
        )
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            mock.patch.object(nexus_shell, "_run_display_command", return_value=completed),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            self.assertEqual(nexus_shell.display_info(), 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("failed in the active session", stderr.getvalue())
        self.assertNotIn("private diagnostic details", stderr.getvalue())


    def test_display_info_normalizes_signal_termination_to_failure(self):
        completed = subprocess.CompletedProcess(
            args=[], returncode=-9, stdout="", stderr=""
        )
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            mock.patch.object(nexus_shell, "_run_display_command", return_value=completed),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            self.assertEqual(nexus_shell.display_info(), 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("failed in the active session", stderr.getvalue())

    def test_display_info_rejects_duplicate_output_identifiers(self):
        completed = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout='DP-1 "First" (enabled)\n  Enabled: yes\nDP-1 "Duplicate" (enabled)\n  Enabled: yes\n',
            stderr="",
        )
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            mock.patch.object(nexus_shell, "_run_display_command", return_value=completed),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            self.assertEqual(nexus_shell.display_info(), 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("duplicate output identifiers", stderr.getvalue())

    def test_display_info_omits_zero_or_negative_scale_values(self):
        completed = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout='DP-1 "Monitor" (enabled)\n  Enabled: yes\n  Scale: 0\n',
            stderr="",
        )
        stdout = io.StringIO()
        with (
            mock.patch.object(nexus_shell, "_run_display_command", return_value=completed),
            contextlib.redirect_stdout(stdout),
        ):
            self.assertEqual(nexus_shell.display_info(), 0)
        import json
        self.assertEqual(json.loads(stdout.getvalue())["outputs"], [
            {"name": "DP-1", "enabled": True}
        ])


    def test_display_info_omits_non_finite_scale_values(self):
        completed = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout='DP-1 "Monitor" (enabled)\n  Enabled: yes\n  Scale: ' + ('9' * 400) + '\n',
            stderr="",
        )
        stdout = io.StringIO()
        with (
            mock.patch.object(nexus_shell, "_run_display_command", return_value=completed),
            contextlib.redirect_stdout(stdout),
        ):
            self.assertEqual(nexus_shell.display_info(), 0)
        import json
        self.assertEqual(json.loads(stdout.getvalue())["outputs"], [
            {"name": "DP-1", "enabled": True}
        ])



    def test_bounded_display_capture_rejects_invalid_limits_before_spawn(self):
        invalid_calls = (
            ({"timeout": 0}, "timeout"),
            ({"timeout": -1}, "timeout"),
            ({"timeout": float("inf")}, "timeout"),
            ({"timeout": float("nan")}, "timeout"),
            ({"timeout": 10 ** 1000}, "timeout"),
            ({"max_bytes": -1}, "max_bytes"),
        )
        for kwargs, message in invalid_calls:
            with self.subTest(kwargs=kwargs):
                with mock.patch.object(nexus_shell.subprocess, "Popen") as popen:
                    with self.assertRaisesRegex(ValueError, message):
                        nexus_shell._run_display_command(["/bin/true"], **kwargs)
                    popen.assert_not_called()

    def test_bounded_display_capture_rejects_invalid_argument_types_before_spawn(self):
        invalid_calls = (
            ({"timeout": "1"}, "timeout"),
            ({"timeout": True}, "timeout"),
            ({"max_bytes": 1.5}, "max_bytes"),
            ({"max_bytes": True}, "max_bytes"),
        )
        for kwargs, message in invalid_calls:
            with self.subTest(kwargs=kwargs):
                with mock.patch.object(nexus_shell.subprocess, "Popen") as popen:
                    with self.assertRaisesRegex(ValueError, message):
                        nexus_shell._run_display_command(["/bin/true"], **kwargs)
                    popen.assert_not_called()

    def test_bounded_display_capture_rejects_empty_command_before_spawn(self):
        with mock.patch.object(nexus_shell.subprocess, "Popen") as popen:
            with self.assertRaisesRegex(ValueError, "command"):
                nexus_shell._run_display_command([])
            popen.assert_not_called()

    def test_bounded_display_capture_rejects_malformed_commands_before_spawn(self):
        invalid_commands = (None, "echo hello", ["echo", 1], [""])
        for command in invalid_commands:
            with self.subTest(command=command):
                with mock.patch.object(nexus_shell.subprocess, "Popen") as popen:
                    with self.assertRaisesRegex(ValueError, "command"):
                        nexus_shell._run_display_command(command)
                    popen.assert_not_called()

    def test_bounded_display_capture_stops_at_first_excess_byte(self):
        completed = nexus_shell._run_display_command(
            ["/usr/bin/python3", "-c", "import sys; sys.stdout.write('x' * 10000)"],
            timeout=2, max_bytes=128,
        )
        self.assertEqual(len(completed.stdout), 129)

    def test_bounded_display_capture_enforces_deadline(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            nexus_shell._run_display_command(
                ["/usr/bin/python3", "-c", "import time; time.sleep(2)"],
                timeout=0.05, max_bytes=128,
            )

    def test_bounded_display_capture_reaps_child_when_pipe_read_fails(self):
        real_popen = subprocess.Popen
        spawned = []

        def track_process(*args, **kwargs):
            process = real_popen(*args, **kwargs)
            spawned.append(process)
            return process

        with (
            mock.patch.object(nexus_shell.subprocess, "Popen", side_effect=track_process),
            mock.patch.object(nexus_shell.os, "read", side_effect=OSError("read failed")),
        ):
            with self.assertRaisesRegex(OSError, "read failed"):
                nexus_shell._run_display_command(
                    ["/usr/bin/python3", "-c", "import sys, time; sys.stdout.write('ready'); sys.stdout.flush(); time.sleep(5)"],
                    timeout=2, max_bytes=128,
                )

        self.assertEqual(len(spawned), 1)
        self.assertIsNotNone(spawned[0].poll())
        self.assertTrue(spawned[0].stdout.closed)

    def test_bounded_display_capture_keeps_output_at_or_below_limit(self):
        completed = nexus_shell._run_display_command(
            ["/usr/bin/python3", "-c", "print('ok')"],
            timeout=2, max_bytes=128,
        )
        self.assertEqual(completed.returncode, 0)
        self.assertEqual(completed.stdout, "ok\n")


    def test_bounded_display_capture_isolates_stdin_and_stderr(self):
        completed = nexus_shell._run_display_command(
            [
                "/usr/bin/python3", "-c",
                "import sys; data=sys.stdin.read(); sys.stderr.write('private diagnostic'); "
                "sys.stdout.write('stdin-eof=' + str(data == ''))",
            ],
            timeout=2, max_bytes=128,
        )
        self.assertEqual(completed.returncode, 0)
        self.assertEqual(completed.stdout, "stdin-eof=True")
        self.assertEqual(completed.stderr, "")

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


    def test_bounded_display_capture_accepts_exact_byte_limit(self):
        completed = nexus_shell._run_display_command(
            ["/usr/bin/python3", "-c", "import sys; sys.stdout.buffer.write(b'x' * 128)"],
            timeout=2, max_bytes=128,
        )
        self.assertEqual(completed.returncode, 0)
        self.assertEqual(completed.stdout, "x" * 128)

    def test_bounded_display_capture_preserves_nonzero_exit_and_partial_output(self):
        completed = nexus_shell._run_display_command(
            ["/usr/bin/python3", "-c", "import sys; sys.stdout.write('partial'); sys.exit(7)"],
            timeout=2, max_bytes=128,
        )
        self.assertEqual(completed.returncode, 7)
        self.assertEqual(completed.stdout, "partial")


    def test_bounded_display_capture_kills_process_that_ignores_terminate(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            nexus_shell._run_display_command(
                ["/usr/bin/python3", "-c", "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(5)"],
                timeout=0.05, max_bytes=128,
            )

    def test_bounded_display_capture_preserves_signal_termination(self):
        completed = nexus_shell._run_display_command(
            ["/usr/bin/python3", "-c", "import os, signal; os.kill(os.getpid(), signal.SIGTERM)"],
            timeout=2, max_bytes=128,
        )
        self.assertEqual(completed.returncode, -15)
        self.assertEqual(completed.stdout, "")


if __name__ == "__main__":
    unittest.main()
