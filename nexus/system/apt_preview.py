"""Safe, read-only APT transaction previews for Nexus OS.

This module deliberately simulates transactions only. Applying a package
transaction belongs to a separately privileged, policy-controlled service.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
import re
import selectors
import signal
import subprocess
import time
import unicodedata
from typing import Callable, Mapping, Sequence


class PackageManagerError(RuntimeError):
    """Invalid request or failed APT preview."""


_PACKAGE_NAME = re.compile(r"[a-z0-9][a-z0-9+.-]{0,127}\Z")
_ARCHITECTURE = re.compile(r"[a-z0-9][a-z0-9-]*\Z")
_DEBIAN_VERSION = re.compile(r"(?:[0-9]+:)?[0-9][A-Za-z0-9.+~-]*\Z")
_MAX_PACKAGES = 32
_MAX_OUTPUT = 2 * 1024 * 1024
_MAX_CHANGES = 256
_MAX_SUMMARY_BYTES = 8 * 1024
_MAX_VERSION_LENGTH = 256
# Remove complete terminal escapes before filtering remaining Unicode controls.
_ANSI_ESCAPE = re.compile(
    r"(?:\x1b\[|\x9b)[0-?]*[ -/]*[@-~]"
    r"|(?:\x1b\]|\x9d)[^\x07\x9c]*(?:\x07|\x1b\\|\x9c|$)"
)


@dataclass(frozen=True)
class PackageChange:
    name: str
    action: str
    version: str | None = None
    architecture: str | None = None


@dataclass(frozen=True)
class TransactionPreview:
    operation: str
    requested: tuple[str, ...]
    changes: tuple[PackageChange, ...]
    summary: str


Runner = Callable[..., subprocess.CompletedProcess[str]]


def _run_bounded(
    command: list[str], *, timeout: int, environment: Mapping[str, str]
) -> subprocess.CompletedProcess[str]:
    """Run APT while bounding captured stdout and stderr in memory.

    Pipes are drained concurrently to avoid deadlocks. On timeout or output
    overflow the child is killed and reaped before returning an error.
    """
    process = subprocess.Popen(
        command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        env=dict(environment), shell=False, close_fds=True,
        start_new_session=True,
    )
    assert process.stdout is not None and process.stderr is not None
    streams = {process.stdout: bytearray(), process.stderr: bytearray()}
    selector: selectors.BaseSelector | None = None
    total = 0
    deadline = time.monotonic() + timeout
    try:
        # Selector creation and pipe registration are fallible too: keep them
        # inside the process-group cleanup boundary.
        selector = selectors.DefaultSelector()
        for stream in streams:
            os.set_blocking(stream.fileno(), False)
            selector.register(stream, selectors.EVENT_READ)
        while selector.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise PackageManagerError("APT preview timed out")
            for key, _ in selector.select(remaining):
                chunk = os.read(key.fd, min(65536, _MAX_OUTPUT + 1 - total))
                if not chunk:
                    selector.unregister(key.fileobj)
                    key.fileobj.close()
                    continue
                total += len(chunk)
                if total > _MAX_OUTPUT:
                    raise PackageManagerError("APT preview output exceeded the safety limit")
                streams[key.fileobj].extend(chunk)
        returncode = process.wait(timeout=max(0.0, deadline - time.monotonic()))
    except BaseException:
        # Any interruption or pipe/selector failure must also stop helpers
        # that inherited the capture pipes, not just the direct child.
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()
        raise
    finally:
        if selector is not None:
            selector.close()
        for stream in streams:
            if not stream.closed:
                stream.close()
        if process.poll() is None:
            process.kill()
            process.wait()
    return subprocess.CompletedProcess(
        command, returncode,
        streams[process.stdout].decode("utf-8", errors="replace"),
        streams[process.stderr].decode("utf-8", errors="replace"),
    )




class AptPreviewService:
    """Generate APT simulations without modifying the host system."""

    def __init__(
        self,
        *,
        apt_get: str = "/usr/bin/apt-get",
        timeout_seconds: int = 45,
        runner: Runner | None = None,
    ) -> None:
        if not os.path.isabs(apt_get):
            raise ValueError("apt-get path must be absolute")
        if not isinstance(timeout_seconds, int) or isinstance(timeout_seconds, bool):
            raise ValueError("timeout must be an integer")
        if not 1 <= timeout_seconds <= 120:
            raise ValueError("timeout must be between 1 and 120 seconds")
        self._apt_get = apt_get
        self._timeout = timeout_seconds
        self._runner = runner

    @staticmethod
    def _validate_packages(packages: Sequence[str]) -> tuple[str, ...]:
        if isinstance(packages, (str, bytes)) or not isinstance(packages, Sequence):
            raise PackageManagerError("packages must be a sequence of package names")
        if not 1 <= len(packages) <= _MAX_PACKAGES:
            raise PackageManagerError(f"request must contain 1..{_MAX_PACKAGES} packages")
        normalized: list[str] = []
        for package in packages:
            if not isinstance(package, str) or not _PACKAGE_NAME.fullmatch(package):
                raise PackageManagerError(f"invalid Debian package name: {package!r}")
            if package in normalized:
                raise PackageManagerError(f"duplicate package requested: {package}")
            normalized.append(package)
        return tuple(normalized)

    def preview(self, operation: str, packages: Sequence[str]) -> TransactionPreview:
        if not isinstance(operation, str) or operation not in {"install", "remove"}:
            raise PackageManagerError("only install and remove previews are supported")
        requested = self._validate_packages(packages)
        command = [
            self._apt_get, "-s", "-q", "--no-install-recommends",
            operation, *requested,
        ]
        environment: Mapping[str, str] = {
            "PATH": "/usr/sbin:/usr/bin:/sbin:/bin",
            "LANG": "C",
            "LC_ALL": "C",
            "DEBIAN_FRONTEND": "noninteractive",
        }
        try:
            if self._runner is None:
                completed = _run_bounded(
                    command, timeout=self._timeout, environment=environment
                )
            else:
                completed = self._runner(
                    command, check=False, capture_output=True, text=True,
                    encoding="utf-8", errors="replace", timeout=self._timeout,
                    env=dict(environment), shell=False,
                )
        except subprocess.TimeoutExpired as exc:
            raise PackageManagerError("APT preview timed out") from exc
        except OSError as exc:
            raise PackageManagerError("APT preview could not be started") from exc

        stdout = completed.stdout or ""
        stderr = completed.stderr or ""
        if len(stdout.encode("utf-8")) + len(stderr.encode("utf-8")) > _MAX_OUTPUT:
            raise PackageManagerError("APT preview output exceeded the safety limit")
        if completed.returncode != 0:
            # APT output may contain repository-controlled text, terminal controls,
            # or local paths. Keep transport errors deliberately non-reflective.
            raise PackageManagerError("APT could not resolve the requested package transaction")

        changes: list[PackageChange] = []
        for line in stdout.splitlines():
            fields = line.split()
            if not fields or fields[0] not in {"Inst", "Remv"}:
                continue
            if len(fields) < 2:
                raise PackageManagerError("APT returned a malformed simulation")
            package_field = fields[1]
            name, separator, architecture = package_field.partition(":")
            if not _PACKAGE_NAME.fullmatch(name):
                raise PackageManagerError("APT returned an invalid package name")
            if separator and not _ARCHITECTURE.fullmatch(architecture):
                raise PackageManagerError("APT returned an invalid package architecture")
            version = None
            if fields[0] == "Inst":
                version_index = 2
                if len(fields) > 2 and fields[2].startswith("["):
                    previous_version = fields[2][1:].removesuffix("]")
                    if (not fields[2].endswith("]") or not previous_version
                            or len(previous_version) > _MAX_VERSION_LENGTH
                            or not _DEBIAN_VERSION.fullmatch(previous_version)):
                        raise PackageManagerError("APT returned an invalid previous package version")
                    version_index = 3
                version_token = fields[version_index] if len(fields) > version_index else None
                if not version_token or not version_token.startswith("("):
                    raise PackageManagerError("APT returned a missing package version")
                if not fields[-1].endswith(")"):
                    raise PackageManagerError("APT returned a malformed package version")
                version = version_token[1:].removesuffix(")")
                if (not version or len(version) > _MAX_VERSION_LENGTH
                        or not _DEBIAN_VERSION.fullmatch(version)):
                    raise PackageManagerError("APT returned an invalid package version")
                if not separator and re.fullmatch(r"\[[^\]]+\]\)?", fields[-1]):
                    candidate = fields[-1].strip("[]()")
                    if not _ARCHITECTURE.fullmatch(candidate):
                        raise PackageManagerError("APT returned an invalid package architecture")
                    architecture = candidate
                    separator = ":"
            if len(changes) >= _MAX_CHANGES:
                raise PackageManagerError("APT preview contains too many package changes")
            changes.append(PackageChange(
                name=name,
                action="install" if fields[0] == "Inst" else "remove",
                version=version,
                architecture=architecture if separator else None,
            ))

        summary_lines = [
            line.strip() for line in stdout.splitlines()
            if line.strip().startswith((
                "The following", "0 upgraded", "Need to get", "After this"
            ))
        ]
        # APT summaries can include repository-controlled text. Strip Unicode
        # control/format characters before exposing them to desktop clients.
        summary_lines = [
            "".join(
                char for char in _ANSI_ESCAPE.sub("", line)
                if unicodedata.category(char) not in {"Cc", "Cf", "Cs"}
            )
            for line in summary_lines
        ]
        summary = "\n".join(summary_lines)
        if len(summary.encode("utf-8")) > _MAX_SUMMARY_BYTES:
            raise PackageManagerError("APT preview summary exceeded the safety limit")
        return TransactionPreview(
            operation=operation,
            requested=requested,
            changes=tuple(changes),
            summary=summary,
        )
