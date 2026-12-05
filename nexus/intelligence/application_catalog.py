"""Load a root-managed, fixed-argv application launch catalog."""
from __future__ import annotations

import json
import os
import stat
from pathlib import Path
from typing import Any

from .action_broker import (
    ActionError,
    _reject_json_constant,
    _validate_json_nesting,
    make_application_launcher,
)

DEFAULT_CATALOG_PATH = Path("/usr/share/nexus/applications.json")
_MAX_CATALOG_BYTES = 64 * 1024


def _read_bounded(stream) -> bytes:
    """Read at most the catalog limit, even if the file grows after fstat."""
    payload = stream.read(_MAX_CATALOG_BYTES + 1)
    if len(payload) > _MAX_CATALOG_BYTES:
        raise ActionError("Application catalog is too large")
    return payload


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ActionError("Application catalog contains a duplicate key")
        result[key] = value
    return result


def load_trusted_catalog(
    path: str | os.PathLike[str] = DEFAULT_CATALOG_PATH,
    *,
    trusted_uid: int = 0,
) -> dict[str, tuple[str, ...]]:
    """Read a small, non-writable-by-others JSON catalog without following symlinks.

    The caller must choose a trusted owner (root for the system catalog). The
    file contains only fixed argv arrays; model-provided text is never parsed
    as a command line. FileNotFoundError is preserved so callers can treat an
    uninstalled optional catalog differently from an unsafe catalog.
    """
    catalog_path = Path(path)
    if not catalog_path.is_absolute():
        raise ActionError("Application catalog path must be absolute")
    try:
        before = catalog_path.lstat()
        if not stat.S_ISREG(before.st_mode):
            raise ActionError("Application catalog must be a regular file")
        if before.st_uid != trusted_uid:
            raise ActionError("Application catalog has an untrusted owner")
        if before.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
            raise ActionError("Application catalog must not be group/world writable")
        if before.st_size > _MAX_CATALOG_BYTES:
            raise ActionError("Application catalog is too large")

        flags = (
            os.O_RDONLY
            | getattr(os, "O_CLOEXEC", 0)
            | getattr(os, "O_NOFOLLOW", 0)
            | getattr(os, "O_NONBLOCK", 0)
        )
        descriptor = os.open(catalog_path, flags)
        try:
            opened = os.fstat(descriptor)
            if not stat.S_ISREG(opened.st_mode):
                raise ActionError("Application catalog must be a regular file")
            if (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino):
                raise ActionError("Application catalog changed while opening")
            if opened.st_uid != trusted_uid or opened.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
                raise ActionError("Application catalog permissions are not trusted")
            if opened.st_size > _MAX_CATALOG_BYTES:
                raise ActionError("Application catalog is too large")
            with os.fdopen(descriptor, "rb") as stream:
                descriptor = -1
                payload = _read_bounded(stream)
            text = payload.decode("utf-8")
            _validate_json_nesting(text)
            document = json.loads(
                text,
                object_pairs_hook=_unique_object,
                parse_constant=_reject_json_constant,
            )
        finally:
            if descriptor >= 0:
                os.close(descriptor)
    except FileNotFoundError:
        raise
    except ActionError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ActionError("Application catalog could not be read") from exc

    if not isinstance(document, dict) or set(document) != {"version", "applications"}:
        raise ActionError("Application catalog has an invalid document shape")
    if type(document["version"]) is not int or document["version"] != 1:
        raise ActionError("Unsupported application catalog version")
    applications = document["applications"]
    if not isinstance(applications, dict):
        raise ActionError("Application catalog applications must be an object")

    # Reuse the launcher's strict ID/argv/executable validation without starting
    # any process; only the trusted mapping is returned to the caller.
    make_application_launcher(applications)
    return {key: tuple(value) for key, value in applications.items()}
