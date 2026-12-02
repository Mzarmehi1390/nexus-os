"""Safe, metadata-only reader for installed freedesktop application entries.

The Exec key is deliberately never read or interpreted. Launch commands must
come from the separately managed fixed-argv catalog.
"""
from __future__ import annotations

import configparser
import os
import re
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

from nexus.desktop.preferences import PreferenceError

_MAX_DESKTOP_FILE_BYTES = 64 * 1024
_MAX_FIELD_LENGTH = 256
_SAFE_DESKTOP_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
_CATEGORY_LABELS = {
    "AudioVideo": "Audio & Video",
    "Development": "Development",
    "Education": "Education",
    "Game": "Games",
    "Graphics": "Graphics",
    "Network": "Internet",
    "Office": "Office",
    "Science": "Science",
    "Settings": "Settings",
    "System": "System",
    "Utility": "Utilities",
}


@dataclass(frozen=True)
class DesktopApplicationMetadata:
    name: str
    category: str
    icon: str | None = None


def _read_desktop_file(path: Path, trusted_uid: int) -> bytes:
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode):
        raise PreferenceError("Desktop entry must be a regular file")
    if before.st_uid != trusted_uid:
        raise PreferenceError("Desktop entry has an untrusted owner")
    if before.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
        raise PreferenceError("Desktop entry is writable by other users")
    if before.st_size > _MAX_DESKTOP_FILE_BYTES:
        raise PreferenceError("Desktop entry is too large")

    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    try:
        opened = os.fstat(descriptor)
        if (
            not stat.S_ISREG(opened.st_mode)
            or (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino)
            or opened.st_uid != trusted_uid
            or opened.st_mode & (stat.S_IWGRP | stat.S_IWOTH)
            or opened.st_size > _MAX_DESKTOP_FILE_BYTES
        ):
            raise PreferenceError("Desktop entry changed or is not trusted")
        chunks = []
        remaining = _MAX_DESKTOP_FILE_BYTES + 1
        while remaining:
            chunk = os.read(descriptor, min(8192, remaining))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        data = b"".join(chunks)
        if len(data) > _MAX_DESKTOP_FILE_BYTES:
            raise PreferenceError("Desktop entry is too large")
        return data
    finally:
        os.close(descriptor)


def _parse_metadata(data: bytes) -> DesktopApplicationMetadata | None:
    try:
        text = data.decode("utf-8")
        parser = configparser.ConfigParser(
            interpolation=None, strict=True, delimiters=("=",), comment_prefixes=("#",),
            inline_comment_prefixes=None, empty_lines_in_values=False,
        )
        parser.optionxform = str
        parser.read_string(text)
    except (UnicodeError, configparser.Error) as exc:
        raise PreferenceError("Desktop entry has invalid syntax or encoding") from exc

    if not parser.has_section("Desktop Entry"):
        return None
    section = parser["Desktop Entry"]
    if section.get("Type", "") != "Application":
        return None
    try:
        if section.getboolean("Hidden", fallback=False) or section.getboolean(
            "NoDisplay", fallback=False
        ):
            return None
    except ValueError as exc:
        raise PreferenceError("Desktop entry has an invalid visibility flag") from exc

    name = section.get("Name", "").strip()
    if not name or len(name) > _MAX_FIELD_LENGTH:
        return None
    raw_categories = section.get("Categories", "")
    categories = [item for item in raw_categories.split(";") if item]
    category = next(
        (_CATEGORY_LABELS[item] for item in categories if item in _CATEGORY_LABELS),
        "Other",
    )
    icon_value = section.get("Icon", "").strip()
    icon = icon_value if icon_value and len(icon_value) <= _MAX_FIELD_LENGTH else None
    return DesktopApplicationMetadata(name=name, category=category, icon=icon)


def load_desktop_metadata(
    applications: Mapping[str, Sequence[str]],
    directories: Sequence[str | os.PathLike[str]] = (
        "/usr/local/share/applications",
        "/usr/share/applications",
    ),
    *,
    trusted_uid: int = 0,
) -> dict[str, DesktopApplicationMetadata]:
    """Intersect trusted launch IDs with root-owned .desktop metadata.

    Directories and files must be owned by trusted_uid and not group/world
    writable. Invalid entries are ignored; unsafe directory configuration
    fails closed. Desktop Exec values are never used.
    """
    result: dict[str, DesktopApplicationMetadata] = {}
    for directory_value in directories:
        directory = Path(directory_value)
        try:
            info = directory.lstat()
        except FileNotFoundError:
            continue
        except OSError as exc:
            raise PreferenceError("Application directory could not be inspected") from exc
        if (
            not stat.S_ISDIR(info.st_mode)
            or info.st_uid != trusted_uid
            or info.st_mode & (stat.S_IWGRP | stat.S_IWOTH)
        ):
            raise PreferenceError("Application directory is not trusted")

        try:
            paths = sorted(directory.glob("*.desktop"))
        except OSError as exc:
            raise PreferenceError("Application directory could not be scanned") from exc
        for path in paths:
            desktop_id = path.name[:-len(".desktop")]
            if desktop_id not in applications or not _SAFE_DESKTOP_ID.fullmatch(desktop_id):
                continue
            try:
                metadata = _parse_metadata(_read_desktop_file(path, trusted_uid))
            except (OSError, PreferenceError):
                continue
            if metadata is not None and desktop_id not in result:
                # Earlier directories have higher precedence (e.g. /usr/local).
                result[desktop_id] = metadata
    return result
