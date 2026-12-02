"""Construction of the user-facing launcher from trusted system sources."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Sequence

from nexus.desktop.desktop_entries import load_desktop_metadata
from nexus.desktop.launcher import LauncherService
from nexus.intelligence.application_catalog import (
    DEFAULT_CATALOG_PATH,
    load_trusted_catalog,
)


def create_system_launcher(
    config_home: str | os.PathLike[str] | None = None,
    *,
    catalog_path: str | os.PathLike[str] = DEFAULT_CATALOG_PATH,
    application_directories: Sequence[str | os.PathLike[str]] = (
        "/usr/local/share/applications",
        "/usr/share/applications",
    ),
    trusted_uid: int = 0,
) -> LauncherService:
    """Build a launcher whose executable argv comes only from the trusted catalog.

    Desktop files contribute display metadata only. Missing application
    directories are tolerated; a missing or unsafe launch catalog is not.
    """
    applications = load_trusted_catalog(catalog_path, trusted_uid=trusted_uid)
    metadata = load_desktop_metadata(
        applications, application_directories, trusted_uid=trusted_uid
    )
    return LauncherService(applications, config_home, metadata=metadata)
