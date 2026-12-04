"""Small, user-scoped desktop preferences with race-resistant persistence.

This module stores Nexus preferences only. It deliberately does not attempt to
change GTK, Qt, or compositor settings; those integrations belong to platform
adapters selected by the desktop implementation.
"""
from __future__ import annotations

import os
from pathlib import Path
import secrets
import stat
from typing import Mapping

_ALLOWED_THEMES = frozenset({"light", "dark", "system"})
_DIRECTORY_FLAGS = (
    os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
    | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
)
_FILE_FLAGS = (
    os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
    | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
)


class PreferenceError(ValueError):
    """A preference is invalid or cannot be safely persisted."""


class ConfigHomeMissing(PreferenceError):
    """The XDG config path was absent when first inspected."""


class ThemePreferences:
    """Persist the user's requested theme in their XDG config directory."""

    def __init__(self, config_home: str | os.PathLike[str] | None = None) -> None:
        raw_home = config_home if config_home is not None else os.environ.get(
            "XDG_CONFIG_HOME", str(Path.home() / ".config")
        )
        self.config_home = Path(raw_home).expanduser()
        if not self.config_home.is_absolute():
            raise PreferenceError("XDG config directory must be an absolute path")
        self.directory = self.config_home / "nexus"
        self.path = self.directory / "theme"

    @staticmethod
    def _open_checked_directory(parent_fd: int, name: str, *, private: bool) -> int:
        try:
            before = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
        except OSError as exc:
            raise PreferenceError("Configuration directory could not be inspected") from exc
        if not stat.S_ISDIR(before.st_mode) or before.st_uid != os.getuid():
            raise PreferenceError("Configuration directory is not trusted")
        if private and before.st_mode & (stat.S_IRWXG | stat.S_IRWXO):
            raise PreferenceError("Nexus configuration directory must be private")
        descriptor = -1
        try:
            descriptor = os.open(name, _DIRECTORY_FLAGS, dir_fd=parent_fd)
            opened = os.fstat(descriptor)
            if (
                not stat.S_ISDIR(opened.st_mode)
                or (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino)
                or opened.st_uid != os.getuid()
                or (private and opened.st_mode & (stat.S_IRWXG | stat.S_IRWXO))
            ):
                raise PreferenceError("Configuration directory changed or is not trusted")
            result = descriptor
            descriptor = -1
            return result
        except OSError as exc:
            raise PreferenceError("Configuration directory could not be opened safely") from exc
        finally:
            if descriptor >= 0:
                os.close(descriptor)

    def _open_config_home(self, *, create: bool) -> int:
        """Open every XDG path component without following symlinks."""
        descriptor = os.open("/", _DIRECTORY_FLAGS)
        try:
            for component in self.config_home.parts[1:]:
                try:
                    before = os.stat(component, dir_fd=descriptor, follow_symlinks=False)
                except FileNotFoundError:
                    if not create:
                        raise ConfigHomeMissing("XDG configuration directory does not exist")
                    try:
                        os.mkdir(component, mode=0o700, dir_fd=descriptor)
                    except FileExistsError:
                        pass
                    before = os.stat(component, dir_fd=descriptor, follow_symlinks=False)
                if not stat.S_ISDIR(before.st_mode):
                    raise PreferenceError("XDG configuration path contains a non-directory")
                next_fd = -1
                try:
                    next_fd = os.open(component, _DIRECTORY_FLAGS, dir_fd=descriptor)
                    opened = os.fstat(next_fd)
                    if (
                        not stat.S_ISDIR(opened.st_mode)
                        or (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino)
                    ):
                        raise PreferenceError("XDG configuration path changed during open")
                    previous_fd = descriptor
                    descriptor = next_fd
                    next_fd = -1
                    os.close(previous_fd)
                finally:
                    if next_fd >= 0:
                        os.close(next_fd)
            config_info = os.fstat(descriptor)
            if config_info.st_uid != os.getuid():
                raise PreferenceError("XDG configuration directory is not trusted")
            result = descriptor
            descriptor = -1
            return result
        except OSError as exc:
            raise PreferenceError("Cannot open XDG configuration directory safely") from exc
        finally:
            if descriptor >= 0:
                os.close(descriptor)

    def _open_directory(self, *, create: bool) -> tuple[int, int]:
        """Return checked config and Nexus directory descriptors."""
        config_fd = self._open_config_home(create=create)
        try:
            config_info = os.fstat(config_fd)
            if not stat.S_ISDIR(config_info.st_mode) or config_info.st_uid != os.getuid():
                raise PreferenceError("XDG configuration directory is not trusted")
            if create:
                try:
                    os.mkdir("nexus", mode=0o700, dir_fd=config_fd)
                except FileExistsError:
                    pass
                except OSError as exc:
                    raise PreferenceError("Cannot create Nexus configuration directory") from exc
            try:
                nexus_fd = self._open_checked_directory(config_fd, "nexus", private=True)
            except PreferenceError:
                if not create:
                    try:
                        os.stat("nexus", dir_fd=config_fd, follow_symlinks=False)
                    except FileNotFoundError:
                        return config_fd, -1
                raise
            return config_fd, nexus_fd
        except BaseException:
            os.close(config_fd)
            raise

    def _read_theme(self, directory_fd: int) -> str:
        try:
            before = os.stat("theme", dir_fd=directory_fd, follow_symlinks=False)
        except FileNotFoundError:
            return "system"
        except OSError as exc:
            raise PreferenceError("Theme preference could not be inspected") from exc
        if not stat.S_ISREG(before.st_mode) or before.st_uid != os.getuid():
            raise PreferenceError("Theme preference is not a trusted regular file")
        if before.st_mode & (stat.S_IRWXG | stat.S_IRWXO) or before.st_size > 64:
            raise PreferenceError("Theme preference has unsafe permissions or size")
        descriptor = -1
        try:
            descriptor = os.open("theme", _FILE_FLAGS, dir_fd=directory_fd)
            opened = os.fstat(descriptor)
            if (
                not stat.S_ISREG(opened.st_mode)
                or (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino)
                or opened.st_uid != os.getuid()
                or opened.st_mode & (stat.S_IRWXG | stat.S_IRWXO)
                or opened.st_size > 64
            ):
                raise PreferenceError("Theme preference changed or is not trusted")
            with os.fdopen(descriptor, "rb") as stream:
                descriptor = -1
                payload = stream.read(65)
            if len(payload) > 64:
                raise PreferenceError("Theme preference is too large")
            try:
                value = payload.decode("ascii").strip()
            except UnicodeError as exc:
                raise PreferenceError("Stored theme preference is invalid") from exc
        except OSError as exc:
            raise PreferenceError("Cannot read theme preference safely") from exc
        finally:
            if descriptor >= 0:
                os.close(descriptor)
        if value not in _ALLOWED_THEMES:
            raise PreferenceError("Stored theme preference is invalid")
        return value

    def get_theme(self) -> str:
        try:
            config_fd, directory_fd = self._open_directory(create=False)
        except ConfigHomeMissing:
            return "system"
        try:
            if directory_fd < 0:
                return "system"
            return self._read_theme(directory_fd)
        finally:
            if directory_fd >= 0:
                os.close(directory_fd)
            os.close(config_fd)

    def set_theme(self, theme: str) -> Mapping[str, str]:
        if not isinstance(theme, str) or theme not in _ALLOWED_THEMES:
            raise PreferenceError("Theme must be light, dark, or system")
        config_fd, directory_fd = self._open_directory(create=True)
        temporary_name = ".theme-" + secrets.token_hex(12)
        descriptor = -1
        replaced = False
        try:
            flags = (
                os.O_WRONLY | os.O_CREAT | os.O_EXCL
                | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
            )
            descriptor = os.open(temporary_name, flags, 0o600, dir_fd=directory_fd)
            with os.fdopen(descriptor, "w", encoding="ascii") as stream:
                descriptor = -1
                stream.write(theme + "\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(
                temporary_name, "theme",
                src_dir_fd=directory_fd, dst_dir_fd=directory_fd,
            )
            replaced = True
            os.fsync(directory_fd)
        except OSError as exc:
            raise PreferenceError("Cannot persist theme preference safely") from exc
        finally:
            try:
                if descriptor >= 0:
                    os.close(descriptor)
            finally:
                try:
                    if directory_fd >= 0:
                        if not replaced:
                            try:
                                os.unlink(temporary_name, dir_fd=directory_fd)
                            except OSError:
                                # Preserve the original write error; the private,
                                # random-named temporary file is harmless to readers.
                                pass
                        os.close(directory_fd)
                finally:
                    os.close(config_fd)
        return {"theme": theme, "stored": "true", "applied": "false"}

    def as_action_adapter(self):
        """Return the narrow callback expected by the Intelligence action broker."""
        return self.set_theme
