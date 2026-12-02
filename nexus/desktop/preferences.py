"""Small, user-scoped desktop preferences with atomic persistence.

This module stores Nexus preferences only. It deliberately does not attempt to
change GTK, Qt, or compositor settings; those integrations belong to platform
adapters selected by the desktop implementation.
"""
from __future__ import annotations

import os
from pathlib import Path
import tempfile
from typing import Mapping

_ALLOWED_THEMES = frozenset({"light", "dark", "system"})


class PreferenceError(ValueError):
    """A preference is invalid or cannot be safely persisted."""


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
    def _reject_symlink_or_non_directory(path: Path) -> None:
        try:
            info = path.lstat()
        except FileNotFoundError:
            return
        if path.is_symlink() or not path.is_dir():
            raise PreferenceError(f"Unsafe configuration path: {path.name}")

    def _prepare_directory(self) -> None:
        try:
            self.config_home.mkdir(mode=0o700, parents=True, exist_ok=True)
            self._reject_symlink_or_non_directory(self.config_home)
            self.directory.mkdir(mode=0o700, exist_ok=True)
            self._reject_symlink_or_non_directory(self.directory)
        except OSError as exc:
            raise PreferenceError("Cannot prepare Nexus configuration directory") from exc

    def get_theme(self) -> str:
        self._prepare_directory()
        try:
            info = self.path.lstat()
        except FileNotFoundError:
            return "system"
        if self.path.is_symlink() or not self.path.is_file():
            raise PreferenceError("Theme preference is not a regular file")
        try:
            value = self.path.read_text(encoding="ascii").strip()
        except OSError as exc:
            raise PreferenceError("Cannot read theme preference") from exc
        if value not in _ALLOWED_THEMES:
            raise PreferenceError("Stored theme preference is invalid")
        return value

    def set_theme(self, theme: str) -> Mapping[str, str]:
        if not isinstance(theme, str) or theme not in _ALLOWED_THEMES:
            raise PreferenceError("Theme must be light, dark, or system")
        self._prepare_directory()
        temporary_path: str | None = None
        try:
            fd, temporary_path = tempfile.mkstemp(prefix=".theme-", dir=self.directory)
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "w", encoding="ascii") as stream:
                stream.write(theme + "\\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary_path, self.path)
            temporary_path = None
            directory_fd = os.open(self.directory, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        except OSError as exc:
            raise PreferenceError("Cannot persist theme preference") from exc
        finally:
            if temporary_path is not None:
                try:
                    os.unlink(temporary_path)
                except FileNotFoundError:
                    pass
        return {"theme": theme, "stored": "true", "applied": "false"}

    def as_action_adapter(self):
        """Return the narrow callback expected by the Intelligence action broker."""
        return self.set_theme
