"""Tests for the cross-process Nexus package-operation lock."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

from nexus.system.operation_lock import OperationLockError, PackageOperationLock


class PackageOperationLockTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp_dir.name)
        self.lock_path = self.directory / "package.lock"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_acquires_and_releases_lock(self):
        lock = PackageOperationLock(self.lock_path)
        with lock.acquire(timeout_seconds=0.1):
            self.assertTrue(self.lock_path.exists())
            with self.assertRaisesRegex(OperationLockError, "in progress"):
                with lock.acquire(timeout_seconds=0):
                    self.fail("contended lock must not be acquired")
        with lock.acquire(timeout_seconds=0.1):
            pass

    def test_excludes_a_separate_process(self):
        lock = PackageOperationLock(self.lock_path)
        child_code = (
            "from nexus.system.operation_lock import PackageOperationLock, OperationLockError\n"
            "import sys\n"
            "try:\n"
            "    with PackageOperationLock(sys.argv[1]).acquire(timeout_seconds=0):\n"
            "        print('unexpectedly-acquired')\n"
            "except OperationLockError:\n"
            "    print('contended')\n"
        )
        environment = os.environ.copy()
        project_root = os.getcwd()
        environment["PYTHONPATH"] = project_root + os.pathsep + environment.get("PYTHONPATH", "")
        with lock.acquire(timeout_seconds=0.1):
            result = subprocess.run(
                [sys.executable, "-c", child_code, str(self.lock_path)],
                cwd=project_root,
                env=environment,
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
        self.assertEqual(
            result.returncode, 0,
            msg=f"child process failed: {result.stderr}",
        )
        self.assertEqual(result.stdout.strip(), "contended")

    def test_releases_lock_when_operation_raises(self):
        lock = PackageOperationLock(self.lock_path)
        with self.assertRaisesRegex(RuntimeError, "operation failed"):
            with lock.acquire(timeout_seconds=0.1):
                raise RuntimeError("operation failed")
        self.assertTrue(self.lock_path.exists())
        with lock.acquire(timeout_seconds=0.1):
            pass
    def test_waits_for_other_thread_then_acquires(self):
        lock = PackageOperationLock(self.lock_path)
        entered = threading.Event()
        release = threading.Event()

        def holder():
            with lock.acquire(timeout_seconds=1):
                entered.set()
                release.wait(1)

        thread = threading.Thread(target=holder)
        thread.start()
        self.assertTrue(entered.wait(1))
        acquired = []

        def waiter():
            with lock.acquire(timeout_seconds=1):
                acquired.append(True)

        waiting_thread = threading.Thread(target=waiter)
        waiting_thread.start()
        time.sleep(0.1)
        self.assertEqual(acquired, [])
        release.set()
        thread.join(1)
        waiting_thread.join(1)
        self.assertEqual(acquired, [True])

    def test_rejects_symlink_lock_file(self):
        target = self.directory / "target"
        target.write_text("not a lock")
        self.lock_path.symlink_to(target)
        with self.assertRaises(OperationLockError):
            with PackageOperationLock(self.lock_path).acquire():
                pass

    def test_rejects_symlink_parent_directory(self):
        real_directory = self.directory / "real"
        real_directory.mkdir()
        alias_directory = self.directory / "alias"
        alias_directory.symlink_to(real_directory, target_is_directory=True)
        with self.assertRaisesRegex(OperationLockError, "real directory"):
            with PackageOperationLock(alias_directory / "package.lock").acquire():
                pass

    def test_rejects_parent_replacement_between_lstat_and_open(self):
        original_directory = self.directory / "original"
        replacement_directory = self.directory / "replacement"
        original_directory.mkdir()
        replacement_directory.mkdir()
        lock_path = original_directory / "package.lock"
        real_open = os.open
        swapped = False

        def swapping_open(path, flags, *args, **kwargs):
            nonlocal swapped
            if Path(path) == original_directory and not swapped:
                original_directory.rename(self.directory / "moved")
                replacement_directory.rename(original_directory)
                swapped = True
            return real_open(path, flags, *args, **kwargs)

        with mock.patch("nexus.system.operation_lock.os.open", side_effect=swapping_open):
            with self.assertRaisesRegex(OperationLockError, "changed during validation"):
                with PackageOperationLock(lock_path).acquire():
                    self.fail("a replaced parent directory must not be trusted")
        self.assertFalse((original_directory / "package.lock").exists())

    def test_rejects_hard_linked_lock_file(self):
        self.lock_path.write_text("")
        alias = self.directory / "alias"
        os.link(self.lock_path, alias)
        with self.assertRaisesRegex(OperationLockError, "hard links"):
            with PackageOperationLock(self.lock_path).acquire():
                pass

    def test_rejects_wrong_owner_expectation(self):
        lock = PackageOperationLock(self.lock_path, expected_uid=os.geteuid() + 1)
        with self.assertRaisesRegex(OperationLockError, "unexpected owner"):
            with lock.acquire():
                pass

    def test_rejects_group_or_world_writable_lock_file(self):
        self.lock_path.touch()
        self.lock_path.chmod(0o666)
        with self.assertRaisesRegex(OperationLockError, "writable by other users"):
            with PackageOperationLock(self.lock_path).acquire():
                pass

    def test_rejects_invalid_timeout(self):
        lock = PackageOperationLock(self.lock_path)
        for value in (-1, 301, float("nan"), float("inf"), True, "1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                with lock.acquire(timeout_seconds=value):
                    pass


if __name__ == "__main__":
    unittest.main()
