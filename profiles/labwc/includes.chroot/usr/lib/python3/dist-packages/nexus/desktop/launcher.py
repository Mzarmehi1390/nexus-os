"""Searchable application catalog and per-user launcher favorites."""
from __future__ import annotations

import json
import os
import re
import stat
import tempfile
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

from nexus.desktop.preferences import PreferenceError

_SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
_MAX_FAVORITES_BYTES = 32 * 1024
_MAX_SEARCH_LENGTH = 256

def _normalize_search_text(value: str) -> str:
    """Normalize Unicode text for accent- and diacritic-insensitive search."""
    normalized = unicodedata.normalize("NFKD", value).casefold()
    # Arabic and Persian keyboards commonly produce different code points
    # for the same Kaf/Yeh and hamza-bearing Alef characters.
    normalized = normalized.translate(str.maketrans({
        "ي": "ی", "ى": "ی", "ك": "ک",
        "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
    }))
    return "".join(
        character for character in normalized
        if character != "ـ" and unicodedata.category(character) != "Mn"
    )

@dataclass(frozen=True)
class LauncherEntry:
    desktop_id: str
    name: str
    category: str
    favorite: bool
    icon: str | None = None


class LauncherService:
    """Expose trusted catalog metadata without executing application commands."""

    def __init__(
        self,
        applications: Mapping[str, Sequence[str]],
        config_home: str | os.PathLike[str] | None = None,
        *,
        categories: Mapping[str, str] | None = None,
        metadata: Mapping[str, object] | None = None,
    ) -> None:
        self._applications = dict(applications)
        for desktop_id, argv in self._applications.items():
            if not isinstance(desktop_id, str) or not _SAFE_ID.fullmatch(desktop_id):
                raise ValueError("Invalid application ID")
            if (
                not isinstance(argv, (tuple, list))
                or not argv
                or any(not isinstance(argument, str) or not argument for argument in argv)
                or not os.path.isabs(argv[0])
            ):
                raise ValueError("Invalid trusted application command")
        self._categories = dict(categories or {})
        self._metadata = dict(metadata or {})
        home = Path(config_home) if config_home is not None else Path(
            os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")
        )
        if not home.is_absolute():
            raise PreferenceError("XDG config directory must be absolute")
        self.directory = home / "nexus"
        self.favorites_path = self.directory / "launcher-favorites.json"

    @staticmethod
    def _display_name(desktop_id: str) -> str:
        leaf = desktop_id.rsplit(".", 1)[-1]
        spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", leaf)
        spaced = re.sub(r"[-_]+", " ", spaced)
        return spaced.strip().title() or desktop_id

    def _read_favorites(self) -> set[str]:
        try:
            directory_info = self.directory.lstat()
        except FileNotFoundError:
            return set()
        except OSError as exc:
            raise PreferenceError("Launcher config directory could not be inspected") from exc
        if (
            not stat.S_ISDIR(directory_info.st_mode)
            or directory_info.st_uid != os.getuid()
            or directory_info.st_mode & (stat.S_IRWXG | stat.S_IRWXO)
        ):
            raise PreferenceError("Launcher config directory is not trusted")

        try:
            path_info = self.favorites_path.lstat()
        except FileNotFoundError:
            return set()
        except OSError as exc:
            raise PreferenceError("Launcher favorites could not be inspected") from exc
        if not stat.S_ISREG(path_info.st_mode):
            raise PreferenceError("Launcher favorites file is not trusted")

        flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
        try:
            descriptor = os.open(self.favorites_path, flags)
            try:
                opened_info = os.fstat(descriptor)
                if (
                    not stat.S_ISREG(opened_info.st_mode)
                    or opened_info.st_dev != path_info.st_dev
                    or opened_info.st_ino != path_info.st_ino
                    or opened_info.st_uid != os.getuid()
                    or opened_info.st_mode & (stat.S_IRWXG | stat.S_IRWXO)
                    or opened_info.st_size > _MAX_FAVORITES_BYTES
                ):
                    raise PreferenceError("Launcher favorites file is not trusted")
                with os.fdopen(descriptor, "rb") as stream:
                    descriptor = -1
                    payload = stream.read(_MAX_FAVORITES_BYTES + 1)
                if len(payload) > _MAX_FAVORITES_BYTES:
                    raise PreferenceError("Launcher favorites file is too large")
                values = json.loads(payload.decode("utf-8"))
            finally:
                if descriptor >= 0:
                    os.close(descriptor)
        except PreferenceError:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise PreferenceError("Launcher favorites file is invalid") from exc
        if not isinstance(values, list) or any(
            not isinstance(item, str) or item not in self._applications for item in values
        ):
            raise PreferenceError("Launcher favorites contain unknown applications")
        if len(set(values)) != len(values):
            raise PreferenceError("Launcher favorites contain duplicate applications")
        return set(values)

    def _write_favorites(self, favorites: set[str]) -> None:
        try:
            self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            directory_info = self.directory.lstat()
            if (
                not stat.S_ISDIR(directory_info.st_mode)
                or directory_info.st_uid != os.getuid()
                or directory_info.st_mode & (stat.S_IRWXG | stat.S_IRWXO)
            ):
                raise PreferenceError("Nexus config path must be a trusted directory")
            if self.favorites_path.is_symlink():
                raise PreferenceError("Launcher favorites must not be a symlink")
            descriptor, temporary_name = tempfile.mkstemp(
                prefix=".launcher-favorites-", dir=self.directory
            )
            try:
                os.fchmod(descriptor, 0o600)
                with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                    json.dump(sorted(favorites), stream, ensure_ascii=False)
                    stream.write("\n")
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary_name, self.favorites_path)
                directory_fd = os.open(
                    self.directory, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
                )
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
            finally:
                if os.path.exists(temporary_name):
                    os.unlink(temporary_name)
        except PreferenceError:
            raise
        except OSError as exc:
            raise PreferenceError("Launcher favorites could not be saved") from exc

    def list_applications(
        self, query: str = "", *, favorites_only: bool = False
    ) -> list[LauncherEntry]:
        if not isinstance(query, str):
            raise ValueError("Search query must be text")
        if len(query) > _MAX_SEARCH_LENGTH:
            raise ValueError("Search query is too long")
        if not isinstance(favorites_only, bool):
            raise ValueError("Favorites filter must be boolean")
        favorites = self._read_favorites()
        tokens = _normalize_search_text(query).split()
        entries: list[LauncherEntry] = []
        for desktop_id in sorted(self._applications, key=str.casefold):
            metadata = self._metadata.get(desktop_id)
            if metadata is not None and getattr(metadata, "visible", True) is False:
                continue
            name = getattr(metadata, "name", None) or self._display_name(desktop_id)
            category = self._categories.get(
                desktop_id, getattr(metadata, "category", None) or "Other"
            )
            icon = getattr(metadata, "icon", None)
            if favorites_only and desktop_id not in favorites:
                continue
            searchable_fields = tuple(_normalize_search_text(field) for field in (name, desktop_id, category))
            if tokens and not all(
                any(token in field for field in searchable_fields) for token in tokens
            ):
                continue
            entries.append(LauncherEntry(desktop_id, name, category, desktop_id in favorites, icon))
        entries.sort(key=lambda entry: (not entry.favorite, entry.desktop_id.casefold()))
        return entries


    def list_categories(self) -> tuple[str, ...]:
        """Return visible catalog categories without reading user preferences."""
        values: set[str] = set()
        for desktop_id in self._applications:
            metadata = self._metadata.get(desktop_id)
            if metadata is not None and getattr(metadata, "visible", True) is False:
                continue
            category = self._categories.get(
                desktop_id, getattr(metadata, "category", None) or "Other"
            )
            values.add(category)
        return tuple(sorted(values, key=lambda value: (value.casefold(), value)))

    def set_favorite(self, desktop_id: str, favorite: bool) -> None:
        if not isinstance(desktop_id, str) or desktop_id not in self._applications:
            raise ValueError("Application is not in the trusted catalog")
        if not isinstance(favorite, bool):
            raise ValueError("Favorite state must be boolean")
        favorites = self._read_favorites()
        if (desktop_id in favorites) == favorite:
            return
        if favorite:
            favorites.add(desktop_id)
        else:
            favorites.discard(desktop_id)
        self._write_favorites(favorites)
