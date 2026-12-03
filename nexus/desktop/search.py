"""Shared Unicode normalization for Nexus desktop search and filters."""

import unicodedata


def normalize_search_text(value: str) -> str:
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
        if character != "ـ" and unicodedata.category(character) not in {"Mn", "Cf"}
    )
