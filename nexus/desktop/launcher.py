"""Searchable application catalog and per-user launcher favorites."""
from __future__ import annotations

import json
import os
import re
import secrets
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

from nexus.desktop.preferences import PreferenceError
from nexus.desktop.search import normalize_search_text

_SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
_MAX_FAVORITES_BYTES = 32 * 1024
_MAX_SEARCH_LENGTH = 256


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

    def _open_favorites_directory(self, *, create: bool) -> int | None:
        """Open the preferences directory without following its final symlink."""
        if create:
            self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            before = self.directory.lstat()
        except FileNotFoundError:
            return None
        except OSError as exc:
            raise PreferenceError("Launcher config directory could not be inspected") from exc
        if (not stat.S_ISDIR(before.st_mode) or before.st_uid != os.getuid()
                or before.st_mode & (stat.S_IRWXG | stat.S_IRWXO)):
            raise PreferenceError("Launcher config directory is not trusted")
        flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
        descriptor = -1
        try:
            descriptor = os.open(self.directory, flags)
            opened = os.fstat(descriptor)
            if (not stat.S_ISDIR(opened.st_mode)
                    or (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino)
                    or opened.st_uid != os.getuid()
                    or opened.st_mode & (stat.S_IRWXG | stat.S_IRWXO)):
                raise PreferenceError("Launcher config directory changed or is not trusted")
            result = descriptor
            descriptor = -1
            return result
        except PreferenceError:
            raise
        except OSError as exc:
            raise PreferenceError("Launcher config directory could not be opened safely") from exc
        finally:
            if descriptor >= 0:
                os.close(descriptor)

    def _read_favorites(self) -> set[str]:
        directory_fd = self._open_favorites_directory(create=False)
        if directory_fd is None:
            return set()
        try:
            try:
                before = os.stat("launcher-favorites.json", dir_fd=directory_fd, follow_symlinks=False)
            except FileNotFoundError:
                return set()
            except OSError as exc:
                raise PreferenceError("Launcher favorites could not be inspected") from exc
            if not stat.S_ISREG(before.st_mode):
                raise PreferenceError("Launcher favorites file is not trusted")
            flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
            descriptor = -1
            try:
                descriptor = os.open("launcher-favorites.json", flags, dir_fd=directory_fd)
                opened = os.fstat(descriptor)
                if (not stat.S_ISREG(opened.st_mode)
                        or (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino)
                        or opened.st_uid != os.getuid()
                        or opened.st_mode & (stat.S_IRWXG | stat.S_IRWXO)
                        or opened.st_size > _MAX_FAVORITES_BYTES):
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
            if not isinstance(values, list) or any(not isinstance(item, str) or item not in self._applications for item in values):
                raise PreferenceError("Launcher favorites contain unknown applications")
            if len(set(values)) != len(values):
                raise PreferenceError("Launcher favorites contain duplicate applications")
            return set(values)
        except PreferenceError:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise PreferenceError("Launcher favorites file is invalid") from exc
        finally:
            os.close(directory_fd)

    def _write_favorites(self, favorites: set[str]) -> None:
        directory_fd = self._open_favorites_directory(create=True)
        if directory_fd is None:
            raise PreferenceError("Launcher config directory is unavailable")
        temporary_name = ".launcher-favorites-" + secrets.token_hex(12)
        descriptor = -1
        try:
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
            descriptor = os.open(temporary_name, flags, 0o600, dir_fd=directory_fd)
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                descriptor = -1
                json.dump(sorted(favorites), stream, ensure_ascii=False)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary_name, "launcher-favorites.json", src_dir_fd=directory_fd, dst_dir_fd=directory_fd)
            os.fsync(directory_fd)
        except OSError as exc:
            raise PreferenceError("Launcher favorites could not be saved") from exc
        finally:
            if descriptor >= 0:
                os.close(descriptor)
            try:
                try:
                    os.unlink(temporary_name, dir_fd=directory_fd)
                except FileNotFoundError:
                    pass
            finally:
                os.close(directory_fd)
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
        tokens = normalize_search_text(query).split()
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
            searchable_fields = tuple(normalize_search_text(field) for field in (name, desktop_id, category))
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
