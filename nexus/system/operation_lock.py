"""Secure inter-process serialization for Nexus package operations.

The lock coordinates Nexus-owned package workflows. APT/dpkg retain their
own native locks; this lock is an additional guard shared by Nexus clients.
"""
from __future__ import annotations

from contextlib import contextmanager
import fcntl
import math
import os
from pathlib import Path
import stat
import time
from typing import Iterator


class OperationLockError(RuntimeError):
    """The package operation lock could not be safely acquired."""


class PackageOperationLock:
    """An advisory, cross-process lock backed by a protected regular file."""

    def __init__(
        self,
        path: str | os.PathLike[str] = "/run/nexus/package-manager.lock",
        *,
        expected_uid: int | None = None,
    ) -> None:
        self._path = Path(path)
        self._expected_uid = os.geteuid() if expected_uid is None else expected_uid
        if not isinstance(self._expected_uid, int) or isinstance(self._expected_uid, bool):
            raise ValueError("expected_uid must be an integer")

    def _open_lock_file(self) -> int:
        parent = self._path.parent
        try:
            parent_info = parent.lstat()
        except OSError as exc:
            raise OperationLockError("lock directory is unavailable") from exc
        if not stat.S_ISDIR(parent_info.st_mode):
            raise OperationLockError("lock parent must be a real directory")
        if parent_info.st_uid != self._expected_uid:
            raise OperationLockError("lock directory has an unexpected owner")
        if parent_info.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
            raise OperationLockError("lock directory is writable by other users")

        directory_flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
        directory_flags |= getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
        try:
            directory_fd = os.open(parent, directory_flags)
        except OSError as exc:
            raise OperationLockError("lock directory could not be opened safely") from exc

        try:
            opened_parent = os.fstat(directory_fd)
            if (
                not stat.S_ISDIR(opened_parent.st_mode)
                or (opened_parent.st_dev, opened_parent.st_ino)
                != (parent_info.st_dev, parent_info.st_ino)
            ):
                raise OperationLockError("lock directory changed during validation")
            if opened_parent.st_uid != self._expected_uid:
                raise OperationLockError("lock directory has an unexpected owner")
            if opened_parent.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
                raise OperationLockError("lock directory is writable by other users")

            flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_CLOEXEC", 0)
            flags |= getattr(os, "O_NOFOLLOW", 0)
            try:
                descriptor = os.open(self._path.name, flags, 0o600, dir_fd=directory_fd)
            except OSError as exc:
                raise OperationLockError("lock file could not be opened safely") from exc

            try:
                info = os.fstat(descriptor)
                if not stat.S_ISREG(info.st_mode):
                    raise OperationLockError("lock path is not a regular file")
                if info.st_uid != self._expected_uid:
                    raise OperationLockError("lock file has an unexpected owner")
                if info.st_nlink != 1:
                    raise OperationLockError("lock file must not have hard links")
                if info.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
                    raise OperationLockError("lock file is writable by other users")
                return descriptor
            except Exception:
                os.close(descriptor)
                raise
        finally:
            os.close(directory_fd)

    @contextmanager
    def acquire(self, *, timeout_seconds: float = 30.0) -> Iterator[None]:
        """Acquire exclusively, waiting at most timeout_seconds."""
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not math.isfinite(timeout_seconds)
            or timeout_seconds < 0
            or timeout_seconds > 300
        ):
            raise ValueError("timeout_seconds must be between 0 and 300")

        descriptor = self._open_lock_file()
        acquired = False
        deadline = time.monotonic() + timeout_seconds
        try:
            while True:
                try:
                    fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    acquired = True
                    break
                except BlockingIOError:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise OperationLockError("another package operation is in progress")
                    time.sleep(min(0.05, remaining))
                except OSError as exc:
                    raise OperationLockError("package operation lock failed") from exc
            yield
        finally:
            try:
                if acquired:
                    fcntl.flock(descriptor, fcntl.LOCK_UN)
            finally:
                os.close(descriptor)
