"""Wire Intelligence to trusted application catalog and desktop preferences."""
from __future__ import annotations

from os import PathLike
from pathlib import Path
from typing import Sequence

from nexus.desktop.preferences import ThemePreferences
from .action_broker import ActionBroker, create_default_broker
from .application_catalog import DEFAULT_CATALOG_PATH, load_trusted_catalog


def create_desktop_broker(
    applications: dict[str, Sequence[str]] | None = None,
    preferences: ThemePreferences | None = None,
    *,
    catalog_path: str | PathLike[str] = DEFAULT_CATALOG_PATH,
    catalog_uid: int = 0,
) -> ActionBroker:
    """Create the desktop broker with a fail-closed, optional system catalog.

    An explicitly injected mapping is useful for controlled tests/platform
    assembly. Otherwise the root-managed catalog is loaded. A missing catalog
    simply leaves app.launch unavailable; an existing but unsafe or malformed
    catalog raises ActionError instead of silently disabling security checks.
    """
    theme_preferences = preferences if preferences is not None else ThemePreferences()
    trusted_applications = applications
    if trusted_applications is None:
        try:
            trusted_applications = load_trusted_catalog(
                catalog_path, trusted_uid=catalog_uid
            )
        except FileNotFoundError:
            trusted_applications = None

    return create_default_broker(
        applications=trusted_applications,
        theme_setter=theme_preferences.set_theme,
    )
