"""Locale helpers shared by Nexus desktop surfaces."""
from __future__ import annotations

import os
from collections.abc import Mapping

RTL_LANGUAGES = frozenset({"ar", "fa", "he", "ur", "ps", "sd", "ug", "yi"})


def locale_language(locale_name: str | None = None, *, environ: Mapping[str, str] | None = None) -> str:
    """Return the normalized language subtag from an explicit or active locale."""
    if not locale_name:
        env = os.environ if environ is None else environ
        locale_name = env.get("LC_ALL") or env.get("LC_MESSAGES") or env.get("LANG") or ""
    normalized = locale_name.split(".", 1)[0].split("@", 1)[0]
    return normalized.replace("-", "_").split("_", 1)[0].lower()


def is_rtl_locale(locale_name: str | None = None, *, environ: Mapping[str, str] | None = None) -> bool:
    """Whether the locale uses a right-to-left writing direction."""
    return locale_language(locale_name, environ=environ) in RTL_LANGUAGES


def text_alignment(locale_name: str | None = None, *, environ: Mapping[str, str] | None = None) -> float:
    """Return GTK-compatible x alignment toward the reading start edge."""
    return 1.0 if is_rtl_locale(locale_name, environ=environ) else 0.0
