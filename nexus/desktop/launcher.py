"""Searchable application catalog and per-user launcher favorites."""
from __future__ import annotations

import json
import os
import re
import stat
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

from nexus.desktop.preferences import PreferenceError

_SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")


@dataclass(frozen=True)
class LauncherEntry:
    desktop_id: str
    name: str
    category: str
    favorite: bool


class LauncherService:
    """Expose trusted catalog metadata without executing application commands."""

    def __init__(
        self,
        applications: Mapping[str, Sequence[str]],
        config_home: str | os.PathLike[str] | None = None,
        *,
        categories: Mapping[str, str] | None = None,
    ) -> None:
        self._applications = dict(applications)
        for desktop_id, argv in self._applications.items():
            if not isinstance(desktop_id, str) or not _SAFE_ID.fullmatch(desktop_id):
                raise ValueError("Invalid application ID")
            if not isinstance(argv, (tuple, list)) or not argv:
                raise ValueError("Invalid trusted application command")
        self._categories = dict(categories or {})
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
        return re.sub(r"[-_]+", " ", leaf).strip().title() or desktop_id

    def _read_favorites(self) -> set[str]:
        try:
            info = self.favorites_path.lstat()
        except FileNotFoundError:
            return set()
        except OSError as exc:
            raise PreferenceError("Launcher favorites could not be inspected") from exc
        if not stat.S_ISREG(info.st_mode) or info.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
            raise PreferenceError("Launcher favorites file is not trusted")
        try:
            with self.favorites_path.open("r", encoding="utf-8") as stream:
                values = json.load(stream)
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise PreferenceError("Launcher favorites file is invalid") from exc
        if not isinstance(values, list) or any(
            not isinstance(item, str) or item not in self._applications for item in values
        ):
            raise PreferenceError("Launcher favorites contain unknown applications")
        return set(values)

    def _write_favorites(self, favorites: set[str]) -> None:
        try:
            self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            directory_info = self.directory.lstat()
            if not stat.S_ISDIR(directory_info.st_mode):
                raise PreferenceError("Nexus config path must be a real directory")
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
                directory_fd = os.open(self.directory, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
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

    def list_applications(self, query: str = "", *, favorites_only: bool = False) -> list[LauncherEntry]:
        if not isinstance(query, str):
            raise ValueError("Search query must be text")
        favorites = self._read_favorites()
        needle = query.casefold().strip()
        entries: list[LauncherEntry] = []
        for desktop_id in sorted(self._applications, key=str.casefold):
            name = self._display_name(desktop_id)
            category = self._categories.get(desktop_id, "Other")
            if favorites_only and desktop_id not in favorites:
                continue
            if needle and needle not in name.casefold() and needle not in desktop_id.casefold():
                continue
            entries.append(LauncherEntry(desktop_id, name, category, desktop_id in favorites))
        return entries

    def set_favorite(self, desktop_id: str, favorite: bool) -> None:
        if desktop_id not in self._applications:
            raise ValueError("Application is not in the trusted catalog")
        if not isinstance(favorite, bool):
            raise ValueError("Favorite state must be boolean")
        favorites = self._read_favorites()
        if favorite:
            favorites.add(desktop_id)
        else:
            favorites.discard(desktop_id)
        self._write_favorites(favorites)
