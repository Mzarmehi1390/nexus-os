"""Locale helpers shared by Nexus desktop surfaces."""
from __future__ import annotations

import os
from collections.abc import Mapping

RTL_LANGUAGES = frozenset({"ar", "fa", "he", "ur", "ps", "sd", "ug", "yi"})
RTL_SCRIPTS = frozenset({"adlm", "arab", "hebr", "mand", "nkoo", "rohg", "syrc", "thaa"})
_POSIX_SCRIPT_MODIFIERS = {"arabic": "Arab", "cyrillic": "Cyrl", "devanagari": "Deva", "latin": "Latn"}


def _locale_parts(locale_name: str) -> tuple[str, str | None]:
    """Return normalized language and optional ISO 15924 script subtags."""
    base, separator, modifier = locale_name.partition("@")
    normalized = base.split(".", 1)[0]
    parts = normalized.replace("-", "_").split("_")
    language = parts[0].lower() if parts else ""
    script = next(
        (part.title() for part in parts[1:] if len(part) == 4 and part.isalpha()),
        None,
    )
    if script is None and separator:
        script = _POSIX_SCRIPT_MODIFIERS.get(modifier.lower())
    return language, script.lower() if script else None


def locale_language(locale_name: str | None = None, *, environ: Mapping[str, str] | None = None) -> str:
    """Return the normalized language subtag from an explicit or active locale."""
    if not locale_name:
        env = os.environ if environ is None else environ
        locale_name = env.get("LC_ALL") or env.get("LC_MESSAGES") or env.get("LANG") or ""
    return _locale_parts(locale_name)[0]


def is_rtl_locale(locale_name: str | None = None, *, environ: Mapping[str, str] | None = None) -> bool:
    """Whether the locale uses a right-to-left language or writing script."""
    if not locale_name:
        env = os.environ if environ is None else environ
        locale_name = env.get("LC_ALL") or env.get("LC_MESSAGES") or env.get("LANG") or ""
    language, script = _locale_parts(locale_name)
    if script is not None:
        return script in RTL_SCRIPTS
    return language in RTL_LANGUAGES


def text_alignment(locale_name: str | None = None, *, environ: Mapping[str, str] | None = None) -> float:
    """Return GTK-compatible x alignment toward the reading start edge."""
    return 1.0 if is_rtl_locale(locale_name, environ=environ) else 0.0
