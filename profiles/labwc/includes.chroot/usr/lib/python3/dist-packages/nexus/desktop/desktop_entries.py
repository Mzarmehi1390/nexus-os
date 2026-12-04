"""Safe, metadata-only reader for installed freedesktop application entries.

The Exec key is deliberately never read or interpreted. Launch commands must
come from the separately managed fixed-argv catalog.
"""
from __future__ import annotations

import configparser
import os
import re
import stat
import unicodedata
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
    visible: bool = True


def _locale_candidates(locale_name: str | None) -> tuple[str, ...]:
    """Return desktop-file locale keys from most to least specific.

    POSIX modifiers follow the optional charset suffix, so parse the modifier
    before removing the encoding (for example sr_RS.UTF-8@latin).
    """
    if not locale_name:
        locale_name = (os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES")
                       or os.environ.get("LANG") or "")
    value = locale_name.replace("-", "_")
    base, separator, modifier = value.partition("@")
    base = base.split(".", 1)[0]
    parts = [part for part in base.split("_") if part]
    candidates = []
    if separator and modifier:
        candidates.extend(
            f"{'_'.join(parts[:index])}@{modifier}"
            for index in range(len(parts), 0, -1)
        )
    candidates.extend(
        "_".join(parts[:index]) for index in range(len(parts), 0, -1)
    )
    return tuple(dict.fromkeys(candidates))


def _unescape_string(value: str) -> str:
    r"""Decode the string escapes defined by the Desktop Entry specification."""
    replacements = {"s": " ", "n": "\n", "t": "\t", "r": "\r", "\\": "\\"}
    result = []
    index = 0
    while index < len(value):
        character = value[index]
        if character != "\\":
            result.append(character)
            index += 1
            continue
        index += 1
        if index >= len(value) or value[index] not in replacements:
            raise PreferenceError("Desktop entry contains an invalid string escape")
        result.append(replacements[value[index]])
        index += 1
    return "".join(result)

def _localized_value(section, key: str, locales: Sequence[str]) -> str:
    for locale_name in locales:
        value = section.get(f"{key}[{locale_name}]", "").strip()
        if value:
            try:
                return _unescape_string(value)
            except PreferenceError:
                # A malformed translation must not hide a valid less-specific
                # translation or the base label; none of these values is executable.
                continue
    return _unescape_string(section.get(key, "").strip())

def _parse_metadata(data: bytes, locale_name: str | None = None) -> DesktopApplicationMetadata | None:
    try:
        text = data.decode("utf-8")
        if "\x00" in text:
            raise PreferenceError("Desktop entry contains a NUL character")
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
    def visibility_flag(key: str) -> bool:
        # The Desktop Entry specification defines booleans as true/false;
        # ConfigParser.getboolean() also accepts yes/no, on/off and 1/0.
        value = section.get(key, "false").strip()
        if value not in ("true", "false"):
            raise PreferenceError("Desktop entry has an invalid visibility flag")
        return value == "true"

    hidden = visibility_flag("Hidden")
    no_display = visibility_flag("NoDisplay")
    if hidden or no_display:
        # Keep a tombstone so a higher-priority hidden entry suppresses lower
        # priority system entries and the launcher does not expose a fallback.
        return DesktopApplicationMetadata("", "Other", None, False)

    # Desktop Entry permits escaped newlines/tabs in strings, but application
    # labels are single-line UI text. Collapse whitespace without removing
    # Unicode format characters such as the Persian ZWNJ/Arabic joiners.
    name = " ".join(_localized_value(
        section, "Name", _locale_candidates(locale_name)
    ).split())
    if not name or len(name) > _MAX_FIELD_LENGTH:
        return None
    raw_categories = section.get("Categories", "")
    categories = [item for item in raw_categories.split(";") if item]
    category = next(
        (_CATEGORY_LABELS[item] for item in categories if item in _CATEGORY_LABELS),
        "Other",
    )
    try:
        icon_value = _unescape_string(section.get("Icon", "").strip())
    except PreferenceError:
        icon_value = ""
    icon = (
        icon_value
        if icon_value and len(icon_value) <= _MAX_FIELD_LENGTH
        and not any(unicodedata.category(char) in {"Cc", "Cs"} for char in icon_value)
        else None
    )
    return DesktopApplicationMetadata(name=name, category=category, icon=icon)


_MAX_DIRECTORY_DEPTH = 32
_MAX_DESKTOP_ENTRIES = 10000


def _read_desktop_file_at(directory_fd: int, filename: str, trusted_uid: int) -> bytes:
    """Open one entry relative to an already trusted directory descriptor."""
    before = os.stat(filename, dir_fd=directory_fd, follow_symlinks=False)
    if not stat.S_ISREG(before.st_mode):
        raise PreferenceError("Desktop entry must be a regular file")
    if before.st_uid != trusted_uid:
        raise PreferenceError("Desktop entry has an untrusted owner")
    if before.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
        raise PreferenceError("Desktop entry is writable by other users")
    if before.st_size > _MAX_DESKTOP_FILE_BYTES:
        raise PreferenceError("Desktop entry is too large")

    flags = (os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
              | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    descriptor = os.open(filename, flags, dir_fd=directory_fd)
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


def _open_directory_without_symlinks(path: Path, flags: int) -> int:
    """Open an absolute directory path one component at a time.

    O_NOFOLLOW on the final component alone does not protect ancestors.
    Descriptor-relative traversal ensures no component in the configured
    root path can redirect discovery through a symlink.
    """
    if not path.is_absolute() or any(part in (".", "..") for part in path.parts[1:]):
        raise PreferenceError("Application directory path must be normalized and absolute")
    descriptor = os.open("/", flags)
    try:
        for component in path.parts[1:]:
            child = os.open(component, flags, dir_fd=descriptor)
            os.close(descriptor)
            descriptor = child
        return descriptor
    except OSError:
        os.close(descriptor)
        raise


def load_desktop_metadata(
    applications: Mapping[str, Sequence[str]],
    directories: Sequence[str | os.PathLike[str]] = (
        "/usr/local/share/applications",
        "/usr/share/applications",
    ),
    *,
    trusted_uid: int = 0,
    locale_name: str | None = None,
) -> dict[str, DesktopApplicationMetadata]:
    """Intersect trusted launch IDs with root-owned .desktop metadata.

    Traversal is descriptor-relative: every child directory and entry is
    opened without following symlinks, avoiding path-based check/use races.
    Directories and files must be owned by trusted_uid and not group/world
    writable. Invalid entries are ignored; unsafe root configuration fails
    closed. Desktop Exec values are never used.
    """
    result: dict[str, DesktopApplicationMetadata] = {}
    blocked_desktop_ids: set[str] = set()
    visited_total = [0]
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

        flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_DIRECTORY", 0)
        flags |= getattr(os, "O_NOFOLLOW", 0)
        try:
            root_fd = _open_directory_without_symlinks(directory, flags)
        except (OSError, PreferenceError) as exc:
            raise PreferenceError("Application directory could not be opened safely") from exc
        try:
            opened_root = os.fstat(root_fd)
            if (
                not stat.S_ISDIR(opened_root.st_mode)
                or (opened_root.st_dev, opened_root.st_ino) != (info.st_dev, info.st_ino)
                or opened_root.st_uid != trusted_uid
                or opened_root.st_mode & (stat.S_IWGRP | stat.S_IWOTH)
            ):
                raise PreferenceError("Application directory changed or is not trusted")

            seen_desktop_ids = set()
            root_collisions = set()
            root_result: dict[str, DesktopApplicationMetadata] = {}

            def scan(directory_fd: int, prefix: str, depth: int) -> None:
                if depth > _MAX_DIRECTORY_DEPTH:
                    return
                try:
                    # Enumerate incrementally so a hostile, oversized directory
                    # cannot force an unbounded os.listdir() allocation before
                    # the global traversal limit is enforced.
                    names = []
                    with os.scandir(directory_fd) as entries:
                        for entry in entries:
                            visited_total[0] += 1
                            if visited_total[0] > _MAX_DESKTOP_ENTRIES:
                                raise PreferenceError(
                                    "Application directory contains too many entries"
                                )
                            names.append(entry.name)
                    names.sort()
                except OSError as exc:
                    raise PreferenceError("Application directory could not be scanned") from exc
                for name in names:
                    try:
                        child_info = os.stat(
                            name, dir_fd=directory_fd, follow_symlinks=False
                        )
                    except OSError:
                        continue
                    if stat.S_ISDIR(child_info.st_mode):
                        if (
                            child_info.st_uid != trusted_uid
                            or child_info.st_mode & (stat.S_IWGRP | stat.S_IWOTH)
                        ):
                            continue
                        child_fd = -1
                        try:
                            child_fd = os.open(name, flags, dir_fd=directory_fd)
                            opened_child = os.fstat(child_fd)
                            if (
                                not stat.S_ISDIR(opened_child.st_mode)
                                or (opened_child.st_dev, opened_child.st_ino)
                                != (child_info.st_dev, child_info.st_ino)
                                or opened_child.st_uid != trusted_uid
                                or opened_child.st_mode & (stat.S_IWGRP | stat.S_IWOTH)
                            ):
                                continue
                            scan(child_fd, f"{prefix}{name}/", depth + 1)
                        except OSError:
                            continue
                        finally:
                            if child_fd >= 0:
                                os.close(child_fd)
                        continue

                    if not name.endswith(".desktop") or not stat.S_ISREG(child_info.st_mode):
                        continue
                    relative = f"{prefix}{name}"
                    desktop_id = relative[:-len(".desktop")].replace("/", "-")
                    if (
                        desktop_id not in applications
                        or not _SAFE_DESKTOP_ID.fullmatch(desktop_id)
                    ):
                        continue
                    if desktop_id in seen_desktop_ids:
                        # Different relative paths can collapse to the same
                        # freedesktop desktop ID (for example foo-bar.desktop
                        # and foo/bar.desktop). Ambiguous identities fail closed.
                        root_result.pop(desktop_id, None)
                        root_collisions.add(desktop_id)
                        continue
                    seen_desktop_ids.add(desktop_id)
                    try:
                        data = _read_desktop_file_at(directory_fd, name, trusted_uid)
                        metadata = _parse_metadata(data, locale_name)
                    except (OSError, PreferenceError):
                        continue
                    if metadata is not None:
                        root_result[desktop_id] = metadata

            scan(root_fd, "", 0)
            # Resolve collisions within this root before merging. A collision
            # in a higher-priority root blocks fallback to lower-priority roots,
            # while a lower-priority collision cannot invalidate an earlier entry.
            for desktop_id in root_collisions:
                if desktop_id not in result:
                    blocked_desktop_ids.add(desktop_id)
            for desktop_id, metadata in root_result.items():
                if desktop_id not in blocked_desktop_ids:
                    result.setdefault(desktop_id, metadata)
        finally:
            os.close(root_fd)
    return result
