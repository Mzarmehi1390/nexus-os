"""Wire the Intelligence broker to user-scoped desktop preferences."""
from __future__ import annotations

from typing import Sequence

from nexus.desktop.preferences import ThemePreferences
from .action_broker import ActionBroker, create_default_broker


def create_desktop_broker(
    applications: dict[str, Sequence[str]] | None = None,
    preferences: ThemePreferences | None = None,
) -> ActionBroker:
    """Create a broker with persistent theme preferences and optional app launch.

    The default theme adapter persists Nexus's preference; it does not claim to
    apply toolkit or compositor themes. Application launching remains disabled
    unless a trusted, fixed-argv catalog is supplied by the desktop platform.
    """
    theme_preferences = preferences if preferences is not None else ThemePreferences()
    return create_default_broker(
        applications=applications,
        theme_setter=theme_preferences.set_theme,
    )
