"""Toolkit-independent keyboard and filtering controller for the Nexus launcher."""
from __future__ import annotations

from dataclasses import dataclass

from nexus.desktop.search import normalize_search_text

from nexus.desktop.launcher import (
    LauncherEntry,
    LauncherService,
)


@dataclass(frozen=True)
class LauncherState:
    query: str
    category: str
    favorites_only: bool
    selected_desktop_id: str | None
    visible_count: int


class LauncherController:
    """Coordinate launcher view state without launching processes itself."""

    ALL_CATEGORIES = "All"

    def __init__(self, service: LauncherService) -> None:
        self._service = service
        self._query = ""
        self._category = self.ALL_CATEGORIES
        self._favorites_only = False
        self._entries: list[LauncherEntry] = []
        self._selected_index = 0
        self._categories = (self.ALL_CATEGORIES,)
        self.refresh()

    @classmethod
    def _build_categories(cls, categories: tuple[str, ...]) -> tuple[str, ...]:
        values = sorted(
            set(categories),
            key=lambda value: (value.casefold(), value),
        )
        unique: list[str] = []
        seen: set[str] = set()
        for value in values:
            folded = normalize_search_text(value)
            if folded not in seen:
                unique.append(value)
                seen.add(folded)
        return (cls.ALL_CATEGORIES, *unique)

    @property
    def entries(self) -> tuple[LauncherEntry, ...]:
        return tuple(self._entries)

    @property
    def selected_entry(self) -> LauncherEntry | None:
        if not self._entries:
            return None
        return self._entries[self._selected_index]

    @property
    def categories(self) -> tuple[str, ...]:
        """Return the category snapshot captured with the initial catalog."""
        return self._categories

    @property
    def state(self) -> LauncherState:
        selected = self.selected_entry
        return LauncherState(
            query=self._query,
            category=self._category,
            favorites_only=self._favorites_only,
            selected_desktop_id=selected.desktop_id if selected else None,
            visible_count=len(self._entries),
        )

    def refresh(self, *, refresh_categories: bool = True) -> tuple[LauncherEntry, ...]:
        """Refresh visible entries; reload category metadata only on catalog refresh."""
        previous_id = self.selected_entry.desktop_id if self.selected_entry else None
        previous_index = self._selected_index

        # Build the complete next snapshot locally. A storage/catalog failure
        # must not leave categories, filters, or selection half-updated.
        categories = (
            self._build_categories(self._service.list_categories())
            if refresh_categories else self._categories
        )
        canonical_categories = {
            normalize_search_text(value): value for value in categories
        }
        category = canonical_categories.get(
            normalize_search_text(self._category), self.ALL_CATEGORIES
        )
        entries = self._service.list_applications(
            self._query, favorites_only=self._favorites_only
        )
        if category != self.ALL_CATEGORIES:
            selected_category = normalize_search_text(category)
            entries = [
                entry for entry in entries
                if normalize_search_text(entry.category) == selected_category
            ]

        if previous_id is not None:
            selected_index = next(
                (index for index, entry in enumerate(entries)
                 if entry.desktop_id == previous_id),
                min(previous_index, max(0, len(entries) - 1)),
            )
        else:
            selected_index = 0

        self._categories = categories
        self._category = category
        self._entries = entries
        self._selected_index = selected_index
        return self.entries

    def set_query(self, query: str) -> tuple[LauncherEntry, ...]:
        if not isinstance(query, str):
            raise ValueError("Search query must be text")
        if len(query) > 256:
            raise ValueError("Search query is too long")
        if query == self._query:
            return self.entries
        previous = self._query
        self._query = query
        try:
            return self.refresh(refresh_categories=False)
        except Exception:
            self._query = previous
            raise

    def set_category(self, category: str) -> tuple[LauncherEntry, ...]:
        if not isinstance(category, str):
            raise ValueError("Unknown launcher category")
        canonical_categories = {
            normalize_search_text(value): value for value in self.categories
        }
        canonical = canonical_categories.get(normalize_search_text(category))
        if canonical is None:
            raise ValueError("Unknown launcher category")
        if canonical == self._category:
            return self.entries
        previous = self._category
        self._category = canonical
        try:
            return self.refresh(refresh_categories=False)
        except Exception:
            self._category = previous
            raise

    def clear_filters(self) -> tuple[LauncherEntry, ...]:
        """Clear search, category, and favorites filters as one state change."""
        previous = (self._query, self._category, self._favorites_only)
        if previous == ("", self.ALL_CATEGORIES, False):
            return self.entries
        self._query = ""
        self._category = self.ALL_CATEGORIES
        self._favorites_only = False
        try:
            return self.refresh(refresh_categories=False)
        except Exception:
            self._query, self._category, self._favorites_only = previous
            raise

    def set_favorites_only(self, enabled: bool) -> tuple[LauncherEntry, ...]:
        if not isinstance(enabled, bool):
            raise ValueError("Favorites filter must be boolean")
        if enabled == self._favorites_only:
            return self.entries
        previous = self._favorites_only
        self._favorites_only = enabled
        try:
            return self.refresh(refresh_categories=False)
        except Exception:
            self._favorites_only = previous
            raise

    def set_filters(
        self, *, query: str, category: str, favorites_only: bool
    ) -> tuple[LauncherEntry, ...]:
        """Apply all launcher filters with one visible-state refresh."""
        if not isinstance(query, str):
            raise ValueError("Search query must be text")
        if len(query) > 256:
            raise ValueError("Search query is too long")
        if not isinstance(category, str):
            raise ValueError("Unknown launcher category")
        if not isinstance(favorites_only, bool):
            raise ValueError("Favorites filter must be boolean")
        canonical_categories = {normalize_search_text(value): value for value in self.categories}
        canonical = canonical_categories.get(normalize_search_text(category))
        if canonical is None:
            raise ValueError("Unknown launcher category")
        requested = (query, canonical, favorites_only)
        current = (self._query, self._category, self._favorites_only)
        if requested == current:
            return self.entries
        previous = current
        self._query, self._category, self._favorites_only = (
            query, canonical, favorites_only
        )
        try:
            return self.refresh(refresh_categories=False)
        except Exception:
            self._query, self._category, self._favorites_only = previous
            raise
    def move_selection(self, offset: int) -> LauncherEntry | None:
        if not isinstance(offset, int) or isinstance(offset, bool):
            raise ValueError("Selection offset must be an integer")
        if not self._entries:
            self._selected_index = 0
            return None
        self._selected_index = min(
            max(self._selected_index + offset, 0), len(self._entries) - 1
        )
        return self.selected_entry

    def move_selection_page(self, direction: int, page_size: int = 8) -> LauncherEntry | None:
        """Move by a bounded page of results without wrapping at either end."""
        if not isinstance(direction, int) or isinstance(direction, bool) or direction not in (-1, 1):
            raise ValueError("Page direction must be -1 or 1")
        if not isinstance(page_size, int) or isinstance(page_size, bool) or page_size < 1:
            raise ValueError("Page size must be a positive integer")
        return self.move_selection(direction * page_size)

    def select_first(self) -> LauncherEntry | None:
        self._selected_index = 0
        return self.selected_entry

    def select_last(self) -> LauncherEntry | None:
        self._selected_index = max(0, len(self._entries) - 1)
        return self.selected_entry

    def select_entry(self, desktop_id: str) -> LauncherEntry | None:
        """Select a currently visible entry by its trusted desktop ID."""
        if not isinstance(desktop_id, str):
            raise ValueError("Application ID must be text")
        for index, entry in enumerate(self._entries):
            if entry.desktop_id == desktop_id:
                self._selected_index = index
                return entry
        raise ValueError("Application is not currently visible")

    def activate_selected(self) -> str | None:
        """Return the selected trusted ID; execution is delegated to the broker."""
        selected = self.selected_entry
        return selected.desktop_id if selected else None

    def toggle_selected_favorite(self) -> tuple[LauncherEntry, ...]:
        selected = self.selected_entry
        if selected is None:
            return self.entries
        self._service.set_favorite(selected.desktop_id, not selected.favorite)
        try:
            return self.refresh(refresh_categories=False)
        except Exception:
            # Keep persisted preferences and the visible controller state in sync.
            self._service.set_favorite(selected.desktop_id, selected.favorite)
            raise

    def handle_key(self, key: str) -> str | None:
        """Handle common launcher keys; Enter returns an ID but never executes it."""
        if key == "ArrowDown":
            self.move_selection(1)
        elif key == "ArrowUp":
            self.move_selection(-1)
        elif key == "PageDown":
            self.move_selection_page(1)
        elif key == "PageUp":
            self.move_selection_page(-1)
        elif key == "Home":
            self.select_first()
        elif key == "End":
            self.select_last()
        elif key == "Escape" and self._query:
            self.set_query("")
        elif key == "Enter":
            return self.activate_selected()
        return None
