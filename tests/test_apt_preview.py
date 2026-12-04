"""Tests for read-only APT transaction previews."""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from unittest import mock

from nexus.system import apt_preview
from nexus.system.apt_preview import AptPreviewService, PackageManagerError


class AptPreviewTests(unittest.TestCase):
    def setUp(self) -> None:
        self.calls = []

    def runner(self, command, **kwargs):
        self.calls.append((command, kwargs))
        return subprocess.CompletedProcess(
            command,
            0,
            stdout=(
                "Inst curl (8.5.0-1 Debian:13/stable [amd64])\n"
                "Inst libcurl4 [8.4.0-1] (8.5.0-1 Debian:13/stable [amd64])\n"
                "Remv old-package [1.0]\n"
                "0 upgraded, 2 newly installed, 1 to remove.\n"
            ),
            stderr="",
        )

    def test_install_preview_uses_simulation_and_fixed_argv(self):
        service = AptPreviewService(runner=self.runner)
        preview = service.preview("install", ["curl"])

        self.assertEqual(preview.operation, "install")
        self.assertEqual(preview.requested, ("curl",))
        self.assertEqual(
            [(change.name, change.action, change.version, change.architecture)
             for change in preview.changes],
            [
                ("curl", "install", "8.5.0-1", "amd64"),
                ("libcurl4", "install", "8.5.0-1", "amd64"),
                ("old-package", "remove", None, None),
            ],
        )
        command, kwargs = self.calls[0]
        self.assertEqual(
            command,
            ["/usr/bin/apt-get", "-s", "-q", "--no-install-recommends",
             "install", "curl"],
        )
        self.assertFalse(kwargs["shell"])
        self.assertEqual(kwargs["timeout"], 45)
        self.assertEqual(kwargs["env"]["LC_ALL"], "C")
        self.assertIn("0 upgraded", preview.summary)

    def test_remove_preview_is_supported(self):
        service = AptPreviewService(runner=self.runner)
        preview = service.preview("remove", ["curl"])
        self.assertEqual(preview.operation, "remove")
        self.assertEqual(self.calls[0][0][-2:], ["remove", "curl"])

    def test_rejects_shell_metacharacters_options_and_newlines(self):
        service = AptPreviewService(runner=self.runner)
        for value in (";id", "--purge", "curl foo", "../curl", "", "curl\n"):
            with self.subTest(value=value), self.assertRaises(PackageManagerError):
                service.preview("install", [value])
        self.assertEqual(self.calls, [])

    def test_rejects_unsupported_operation_and_duplicate_names(self):
        service = AptPreviewService(runner=self.runner)
        with self.assertRaises(PackageManagerError):
            service.preview("upgrade", ["curl"])
        with self.assertRaises(PackageManagerError):
            service.preview(["install"], ["curl"])
        with self.assertRaises(PackageManagerError):
            service.preview("install", ["curl", "curl"])
        self.assertEqual(self.calls, [])

    def test_rejects_too_many_packages(self):
        service = AptPreviewService(runner=self.runner)
        with self.assertRaises(PackageManagerError):
            service.preview("install", [f"pkg{i}" for i in range(33)])

    def test_rejects_malformed_package_metadata_from_apt(self):
        def malformed_runner(command, **kwargs):
            return subprocess.CompletedProcess(command, 0, "Inst ../bad (1.0)\n", "")
        with self.assertRaisesRegex(PackageManagerError, "invalid package name"):
            AptPreviewService(runner=malformed_runner).preview("install", ["curl"])

        def malformed_arch_runner(command, **kwargs):
            return subprocess.CompletedProcess(command, 0, "Inst curl:bad_arch (1.0)\n", "")
        with self.assertRaisesRegex(PackageManagerError, "invalid package architecture"):
            AptPreviewService(runner=malformed_arch_runner).preview("install", ["curl"])

        def malformed_arch_annotation_runner(command, **kwargs):
            return subprocess.CompletedProcess(command, 0, "Inst curl (1.0 Debian:13/stable [bad_arch])\n", "")
        with self.assertRaisesRegex(PackageManagerError, "invalid package architecture"):
            AptPreviewService(runner=malformed_arch_annotation_runner).preview("install", ["curl"])

    def test_validates_debian_version_tokens_before_exposing_them(self):
        def version_runner(version):
            def run(command, **kwargs):
                return subprocess.CompletedProcess(command, 0, f"Inst curl ({version})\n", "")
            return run

        preview = AptPreviewService(runner=version_runner("2:8.5.0-1")).preview("install", ["curl"])
        self.assertEqual(preview.changes[0].version, "2:8.5.0-1")

        for version in ("1.0\u202e", "1.0\x7f", "1.0/evil", "not-a-version"):
            with self.subTest(version=version), self.assertRaisesRegex(
                PackageManagerError, "invalid package version"
            ):
                AptPreviewService(runner=version_runner(version)).preview("install", ["curl"])

        def missing_version_runner(command, **kwargs):
            return subprocess.CompletedProcess(command, 0, "Inst curl\n", "")
        with self.assertRaisesRegex(PackageManagerError, "missing package version"):
            AptPreviewService(runner=missing_version_runner).preview("install", ["curl"])

        def misplaced_version_runner(command, **kwargs):
            return subprocess.CompletedProcess(command, 0, "Inst curl unexpected (1.0)\n", "")
        with self.assertRaisesRegex(PackageManagerError, "missing package version"):
            AptPreviewService(runner=misplaced_version_runner).preview("install", ["curl"])

        def unterminated_version_runner(command, **kwargs):
            return subprocess.CompletedProcess(command, 0, "Inst curl (1.0\n", "")
        with self.assertRaisesRegex(PackageManagerError, "malformed package version"):
            AptPreviewService(runner=unterminated_version_runner).preview("install", ["curl"])

        def invalid_previous_version_runner(command, **kwargs):
            return subprocess.CompletedProcess(command, 0, "Inst curl [old/invalid] (1.0)\n", "")
        with self.assertRaisesRegex(PackageManagerError, "invalid previous package version"):
            AptPreviewService(runner=invalid_previous_version_runner).preview("install", ["curl"])

    def test_rejects_excessive_change_count_and_summary(self):
        def many_changes(command, **kwargs):
            output = "".join(f"Inst pkg{i} (1.0)\n" for i in range(257))
            return subprocess.CompletedProcess(command, 0, output, "")
        with self.assertRaisesRegex(PackageManagerError, "too many package changes"):
            AptPreviewService(runner=many_changes).preview("install", ["curl"])

        def long_summary(command, **kwargs):
            return subprocess.CompletedProcess(
                command, 0, "The following packages will be installed: " + "x" * 9000, ""
            )
        with self.assertRaisesRegex(PackageManagerError, "summary exceeded"):
            AptPreviewService(runner=long_summary).preview("install", ["curl"])

    def test_sanitizes_control_and_bidi_characters_in_summary(self):
        def noisy_runner(command, **kwargs):
            return subprocess.CompletedProcess(
                command, 0,
                "0 upgraded, 1 newly installed, 0 to remove.\x1b[31mALERT\x1b[0m\x9b32mNOTICE\u202e\x7f"
                "\nThe following packages will be installed:\x9d0;spoofed title\x9ccurl",
                "",
            )

        preview = AptPreviewService(runner=noisy_runner).preview("install", ["curl"])
        self.assertIn("ALERT", preview.summary)
        for forbidden in ("\x1b", "\x9b", "\x9d", "\x9c", "\u202e", "\x7f", "[31m", "[0m", "32m", "spoofed title"):
            self.assertNotIn(forbidden, preview.summary)
        self.assertIn("curl", preview.summary)

    def test_sanitizes_unterminated_osc_sequence_to_end_of_summary_line(self):
        def noisy_runner(command, **kwargs):
            return subprocess.CompletedProcess(
                command, 0,
                "0 upgraded, 1 newly installed\nThe following packages will be installed:\x1b]0;hidden-terminal-title",
                "",
            )

        preview = AptPreviewService(runner=noisy_runner).preview("install", ["curl"])
        self.assertIn("0 upgraded", preview.summary)
        self.assertNotIn("hidden-terminal-title", preview.summary)
        self.assertNotIn("]0;", preview.summary)
    def test_reports_apt_failure_without_reflecting_repository_output(self):
        def failed_runner(command, **kwargs):
            return subprocess.CompletedProcess(
                command, 100, "", "E: private-repository.internal/path\\x1b[31msecret"
            )

        service = AptPreviewService(runner=failed_runner)
        with self.assertRaises(PackageManagerError) as caught:
            service.preview("install", ["missing-package"])
        self.assertIn("could not resolve", str(caught.exception))
        self.assertNotIn("private-repository", str(caught.exception))
        self.assertNotIn("secret", str(caught.exception))


    def test_real_apt_process_output_is_bounded_during_capture(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = os.path.join(directory, "fake-apt-get")
            with open(executable, "w", encoding="utf-8") as script:
                script.write("#!/bin/sh\nhead -c 2100000 /dev/zero\n")
            os.chmod(executable, 0o700)
            with self.assertRaisesRegex(PackageManagerError, "output exceeded"):
                AptPreviewService(apt_get=executable).preview("install", ["curl"])


    def test_accepts_output_at_exact_combined_capture_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = os.path.join(directory, "fake-apt-get")
            with open(executable, "w", encoding="utf-8") as script:
                script.write(
                    "#!/bin/sh\n"
                    "head -c 1048576 /dev/zero\n"
                    "head -c 1048576 /dev/zero >&2\n"
                )
            os.chmod(executable, 0o700)
            preview = AptPreviewService(apt_get=executable).preview(
                "install", ["curl"]
            )
            self.assertEqual(preview.changes, ())
            self.assertEqual(preview.summary, "")

    def test_bounds_combined_stdout_and_stderr_while_draining_both(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = os.path.join(directory, "fake-apt-get")
            with open(executable, "w", encoding="utf-8") as script:
                script.write(
                    "#!/bin/sh\n"
                    "head -c 1048577 /dev/zero\n"
                    "head -c 1048577 /dev/zero >&2\n"
                )
            os.chmod(executable, 0o700)
            with self.assertRaisesRegex(PackageManagerError, "output exceeded"):
                AptPreviewService(apt_get=executable).preview(
                    "install", ["curl"]
                )

    def test_output_overflow_kills_descendants_holding_capture_pipes(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = os.path.join(directory, "fake-apt-get")
            pid_file = os.path.join(directory, "child.pid")
            with open(executable, "w", encoding="utf-8") as script:
                script.write(
                    "#!/bin/sh\n"
                    "sleep 30 &\n"
                    "echo $! > " + repr(pid_file) + "\n"
                    "head -c 2100000 /dev/zero\n"
                    "wait\n"
                )
            os.chmod(executable, 0o700)
            with self.assertRaisesRegex(PackageManagerError, "output exceeded"):
                AptPreviewService(apt_get=executable).preview("install", ["curl"])
            with open(pid_file, encoding="utf-8") as child_file:
                child_pid = int(child_file.read().strip())
            stat_path = f"/proc/{child_pid}/stat"
            if os.path.exists(stat_path):
                with open(stat_path, encoding="utf-8") as stat_file:
                    state = stat_file.read().split()[2]
                self.assertEqual(state, "Z")

    def test_selector_creation_failure_kills_descendants(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = os.path.join(directory, "fake-apt-get")
            pid_file = os.path.join(directory, "child.pid")
            with open(executable, "w", encoding="utf-8") as script:
                script.write(
                    "#!/bin/sh\\n"
                    "sleep 30 &\\n"
                    "echo $! > " + repr(pid_file) + "\\n"
                    "wait\\n"
                )
            os.chmod(executable, 0o700)

            def failing_selector():
                import time
                deadline = time.monotonic() + 2
                while not os.path.exists(pid_file) and time.monotonic() < deadline:
                    time.sleep(0.01)
                if not os.path.exists(pid_file):
                    raise AssertionError("child did not start before selector failure")
                raise OSError("injected selector creation failure")

            with mock.patch.object(
                apt_preview.selectors, "DefaultSelector",
                side_effect=failing_selector,
            ):
                with self.assertRaisesRegex(OSError, "injected selector creation failure"):
                    apt_preview._run_bounded(
                        [executable], timeout=5,
                        environment={"PATH": "/usr/bin:/bin"},
                    )

            with open(pid_file, encoding="utf-8") as child_file:
                child_pid = int(child_file.read().strip())
            stat_path = f"/proc/{child_pid}/stat"
            if os.path.exists(stat_path):
                with open(stat_path, encoding="utf-8") as stat_file:
                    state = stat_file.read().split()[2]
                self.assertEqual(state, "Z")

    def test_pipe_read_failure_kills_descendants_holding_capture_pipes(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = os.path.join(directory, "fake-apt-get")
            pid_file = os.path.join(directory, "child.pid")
            with open(executable, "w", encoding="utf-8") as script:
                script.write(
                    "#!/bin/sh\n"
                    "sleep 30 &\n"
                    "echo $! > " + repr(pid_file) + "\n"
                    "echo ready\n"
                    "sleep 0.1\n"
                    "echo trigger\n"
                    "wait\n"
                )
            os.chmod(executable, 0o700)
            original_read = os.read
            calls = 0

            def failing_read(fd, size):
                nonlocal calls
                calls += 1
                if calls > 1:
                    import time
                    deadline = time.monotonic() + 2
                    while not os.path.exists(pid_file) and time.monotonic() < deadline:
                        time.sleep(0.01)
                    if not os.path.exists(pid_file):
                        raise AssertionError("child did not start before injected read failure")
                    raise OSError("injected pipe read failure")
                return original_read(fd, size)

            with mock.patch.object(apt_preview.os, "read", side_effect=failing_read):
                with self.assertRaisesRegex(OSError, "injected pipe read failure"):
                    apt_preview._run_bounded(
                        [executable], timeout=5,
                        environment={"PATH": "/usr/bin:/bin"},
                    )

            with open(pid_file, encoding="utf-8") as child_file:
                child_pid = int(child_file.read().strip())
            stat_path = f"/proc/{child_pid}/stat"
            if os.path.exists(stat_path):
                with open(stat_path, encoding="utf-8") as stat_file:
                    state = stat_file.read().split()[2]
                self.assertEqual(state, "Z")

    def test_timeout_kills_descendants_holding_capture_pipes(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = os.path.join(directory, "fake-apt-get")
            with open(executable, "w", encoding="utf-8") as script:
                script.write("#!/bin/sh\nsleep 30 &\nwait\n")
            os.chmod(executable, 0o700)
            with self.assertRaisesRegex(PackageManagerError, "timed out"):
                AptPreviewService(
                    apt_get=executable, timeout_seconds=1
                ).preview("install", ["curl"])

    def test_translates_timeout_and_spawn_errors(self):
        def timeout_runner(command, **kwargs):
            raise subprocess.TimeoutExpired(command, 45)

        def spawn_error_runner(command, **kwargs):
            raise FileNotFoundError("apt-get")

        with self.assertRaisesRegex(PackageManagerError, "timed out"):
            AptPreviewService(runner=timeout_runner).preview("install", ["curl"])
        with self.assertRaisesRegex(PackageManagerError, "could not be started"):
            AptPreviewService(runner=spawn_error_runner).preview("install", ["curl"])

    def test_rejects_non_absolute_executable_and_invalid_timeout(self):
        with self.assertRaises(ValueError):
            AptPreviewService(apt_get="apt-get")
        with self.assertRaises(ValueError):
            AptPreviewService(timeout_seconds=0)


if __name__ == "__main__":
    unittest.main()
