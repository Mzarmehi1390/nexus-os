import tempfile
import unittest
from unittest.mock import patch

from nexus.desktop.launcher import LauncherService
from nexus.desktop.launcher_controller import LauncherController
from nexus.desktop.search import normalize_search_text


class LauncherControllerTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.apps = {
            "org.nexus.CodeEditor": ("/usr/bin/true",),
            "org.nexus.Terminal": ("/usr/bin/true",),
            "org.nexus.FileManager": ("/usr/bin/true",),
        }
        self.service = LauncherService(
            self.apps,
            self.temporary.name,
            categories={
                "org.nexus.CodeEditor": "Development",
                "org.nexus.Terminal": "System",
                "org.nexus.FileManager": "System",
            },
        )
        self.controller = LauncherController(self.service)

    def test_initial_state_and_category_list(self):
        self.assertEqual(self.controller.state.visible_count, 3)
        self.assertEqual(self.controller.categories, ("All", "Development", "System"))
        self.assertEqual(self.controller.selected_entry.desktop_id, "org.nexus.CodeEditor")

    def test_refresh_reads_preferences_once_while_updating_categories(self):
        with patch.object(self.service, "list_applications", wraps=self.service.list_applications) as listing:
            self.controller.refresh()
        self.assertEqual(listing.call_count, 1)

    def test_set_filters_applies_all_values_in_one_refresh(self):
        with patch.object(self.service, "list_applications", wraps=self.service.list_applications) as listing:
            entries = self.controller.set_filters(
                query="terminal", category="System", favorites_only=False
            )
        self.assertEqual([entry.desktop_id for entry in entries], ["org.nexus.Terminal"])
        self.assertEqual(self.controller.state.query, "terminal")
        self.assertEqual(self.controller.state.category, "System")
        self.assertFalse(self.controller.state.favorites_only)
        # Refresh also reads the complete catalog to keep category choices current.
        self.assertEqual(listing.call_count, 1)

    def test_individual_filter_setters_skip_unchanged_catalog_reads(self):
        cases = (
            lambda: self.controller.set_query(""),
            lambda: self.controller.set_category("All"),
            lambda: self.controller.set_favorites_only(False),
        )
        for setter in cases:
            with self.subTest(setter=setter), patch.object(
                self.service, "list_applications", wraps=self.service.list_applications
            ) as listing:
                self.assertEqual(setter(), self.controller.entries)
                listing.assert_not_called()
    def test_set_filters_skips_catalog_read_when_values_are_unchanged(self):
        before = self.controller.entries
        with patch.object(self.service, "list_applications", wraps=self.service.list_applications) as listing:
            entries = self.controller.set_filters(
                query="", category="All", favorites_only=False
            )
        self.assertEqual(entries, before)
        listing.assert_not_called()

    def test_set_filters_rolls_back_all_values_when_refresh_fails(self):
        before = self.controller.state
        with patch.object(self.service, "list_applications", side_effect=RuntimeError("storage unavailable")):
            with self.assertRaises(RuntimeError):
                self.controller.set_filters(query="terminal", category="System", favorites_only=True)
        self.assertEqual(self.controller.state, before)

    def test_set_filters_rejects_invalid_values_without_mutation(self):
        before = self.controller.state
        invalid = (
            {"query": "x" * 257, "category": "All", "favorites_only": False},
            {"query": "", "category": "missing", "favorites_only": False},
            {"query": "", "category": "All", "favorites_only": 1},
        )
        for values in invalid:
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    self.controller.set_filters(**values)
                self.assertEqual(self.controller.state, before)
    def test_keyboard_navigation_is_bounded(self):
        self.controller.handle_key("ArrowUp")
        self.assertEqual(self.controller.selected_entry.desktop_id, "org.nexus.CodeEditor")
        self.controller.handle_key("End")
        self.assertEqual(self.controller.selected_entry.desktop_id, "org.nexus.Terminal")
        self.controller.handle_key("ArrowDown")
        self.assertEqual(self.controller.selected_entry.desktop_id, "org.nexus.Terminal")
        self.controller.handle_key("Home")
        self.assertEqual(self.controller.selected_entry.desktop_id, "org.nexus.CodeEditor")

    def test_page_navigation_moves_eight_items_and_stays_bounded(self):
        apps = {f"org.example.App{index:02d}": ("/usr/bin/true",) for index in range(12)}
        service = LauncherService(apps, self.temporary.name)
        controller = LauncherController(service)

        controller.handle_key("PageDown")
        self.assertEqual(controller.selected_entry.desktop_id, "org.example.App08")
        controller.handle_key("PageDown")
        self.assertEqual(controller.selected_entry.desktop_id, "org.example.App11")
        controller.handle_key("PageUp")
        self.assertEqual(controller.selected_entry.desktop_id, "org.example.App03")
        controller.handle_key("Home")
        controller.handle_key("PageUp")
        self.assertEqual(controller.selected_entry.desktop_id, "org.example.App00")

    def test_page_navigation_rejects_invalid_parameters(self):
        with self.assertRaises(ValueError):
            self.controller.move_selection_page(0)
        with self.assertRaises(ValueError):
            self.controller.move_selection_page(1, 0)
        with self.assertRaises(ValueError):
            self.controller.move_selection_page(True)

    def test_explicit_selection_tracks_the_visible_application(self):
        selected = self.controller.select_entry("org.nexus.Terminal")
        self.assertEqual(selected.desktop_id, "org.nexus.Terminal")
        self.assertEqual(self.controller.activate_selected(), "org.nexus.Terminal")
        with self.assertRaises(ValueError):
            self.controller.select_entry("org.unknown.App")

    def test_enter_returns_id_without_executing(self):
        self.assertEqual(self.controller.handle_key("Enter"), "org.nexus.CodeEditor")

    def test_category_filter_normalizes_arabic_and_persian_variants(self):
        service = LauncherService(
            self.apps,
            self.temporary.name,
            categories={
                "org.nexus.CodeEditor": "یادداشت‌ها",
                "org.nexus.Terminal": "System",
                "org.nexus.FileManager": "System",
            },
        )
        controller = LauncherController(service)

        entries = controller.set_category("يادداشت‌ها")

        self.assertEqual([entry.desktop_id for entry in entries], ["org.nexus.CodeEditor"])
        self.assertEqual(
            normalize_search_text(controller.state.category),
            normalize_search_text("یادداشت‌ها"),
        )

    def test_set_filters_normalizes_arabic_and_persian_category_variants(self):
        service = LauncherService(
            self.apps,
            self.temporary.name,
            categories={
                "org.nexus.CodeEditor": "یادداشت‌ها",
                "org.nexus.Terminal": "System",
                "org.nexus.FileManager": "System",
            },
        )
        controller = LauncherController(service)

        entries = controller.set_filters(
            query="", category="يادداشت‌ها", favorites_only=False
        )

        self.assertEqual([entry.desktop_id for entry in entries], ["org.nexus.CodeEditor"])
        self.assertEqual(controller.state.category, "یادداشت‌ها")
    def test_search_matches_application_category(self):
        entries = self.controller.set_query("development")
        self.assertEqual(
            [entry.desktop_id for entry in entries],
            ["org.nexus.CodeEditor"],
        )

        self.controller.set_query("")
        self.controller.set_category("System")
        self.assertEqual(
            [entry.desktop_id for entry in self.controller.entries],
            ["org.nexus.FileManager", "org.nexus.Terminal"],
        )
        self.controller.set_query("terminal")
        self.assertEqual(
            [entry.desktop_id for entry in self.controller.entries],
            ["org.nexus.Terminal"],
        )

    def test_refresh_updates_categories_when_catalog_changes(self):
        self.service._applications["org.nexus.Settings"] = ("/usr/bin/true",)
        self.service._categories["org.nexus.Settings"] = "Utilities"

        self.controller.refresh()

        self.assertIn("Utilities", self.controller.categories)
        self.assertEqual(self.controller.set_category("Utilities")[0].desktop_id, "org.nexus.Settings")

    def test_refresh_keeps_previous_snapshot_when_catalog_read_fails(self):
        self.controller.set_category("System")
        self.controller.select_entry("org.nexus.Terminal")
        before_state = self.controller.state
        before_categories = self.controller.categories
        self.service._applications["org.nexus.Settings"] = ("/usr/bin/true",)
        self.service._categories["org.nexus.Settings"] = "Utilities"

        with patch.object(
            self.service, "list_applications", side_effect=RuntimeError("catalog unavailable")
        ):
            with self.assertRaises(RuntimeError):
                self.controller.refresh()

        self.assertEqual(self.controller.state, before_state)
        self.assertEqual(self.controller.categories, before_categories)
    def test_refresh_resets_removed_category_to_all(self):
        self.controller.set_category("Development")
        self.service._applications.pop("org.nexus.CodeEditor")
        self.service._categories.pop("org.nexus.CodeEditor")

        entries = self.controller.refresh()

        self.assertEqual(self.controller.state.category, "All")
        self.assertEqual(len(entries), 2)

    def test_selection_is_preserved_when_possible(self):
        self.controller.move_selection(1)
        selected_id = self.controller.selected_entry.desktop_id
        self.controller.set_query("org.nexus")
        self.assertEqual(self.controller.selected_entry.desktop_id, selected_id)

    def test_favorite_toggle_and_filter(self):
        self.controller.handle_key("End")
        self.controller.toggle_selected_favorite()
        self.assertTrue(self.service.list_applications(favorites_only=True)[0].favorite)
        self.controller.set_favorites_only(True)
        self.assertEqual(len(self.controller.entries), 1)
        self.assertTrue(self.controller.entries[0].favorite)

    def test_removing_selected_favorite_keeps_selection_valid(self):
        self.service.set_favorite("org.nexus.Terminal", True)
        self.service.set_favorite("org.nexus.FileManager", True)
        self.controller.set_favorites_only(True)
        self.controller.select_entry("org.nexus.Terminal")

        self.controller.toggle_selected_favorite()

        self.assertEqual(
            [entry.desktop_id for entry in self.controller.entries],
            ["org.nexus.FileManager"],
        )
        self.assertEqual(
            self.controller.state.selected_desktop_id,
            "org.nexus.FileManager",
        )
        self.assertEqual(self.controller.activate_selected(), "org.nexus.FileManager")

    def test_favorite_toggle_rolls_back_persistence_when_refresh_fails(self):
        selected = self.controller.selected_entry
        self.assertFalse(selected.favorite)
        before = self.controller.state

        with patch.object(
            self.service,
            "list_applications",
            side_effect=RuntimeError("catalog temporarily unavailable"),
        ):
            with self.assertRaises(RuntimeError):
                self.controller.toggle_selected_favorite()

        self.assertFalse(
            self.service.list_applications()[0].favorite
        )
        self.assertEqual(self.controller.state, before)
    def test_empty_results_are_safe(self):
        self.controller.set_query("no-such-application")
        self.assertIsNone(self.controller.selected_entry)
        self.assertIsNone(self.controller.handle_key("Enter"))
        self.assertIsNone(self.controller.handle_key("ArrowDown"))
        self.assertIsNone(self.controller.select_last())

    def test_search_rejects_oversized_query_without_changing_state(self):
        self.controller.set_query("terminal")
        before = self.controller.state
        with self.assertRaises(ValueError):
            self.controller.set_query("x" * 257)
        self.assertEqual(self.controller.state, before)
        with self.assertRaises(ValueError):
            self.service.list_applications("x" * 257)

    def test_invalid_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            self.controller.set_query(None)
        with self.assertRaises(ValueError):
            self.controller.set_category("Unknown")
        with self.assertRaises(ValueError):
            self.controller.set_favorites_only(1)
        with self.assertRaises(ValueError):
            self.controller.move_selection(True)



    def test_escape_clears_search_and_restores_visible_applications(self):
        self.controller.set_query("terminal")
        self.assertEqual(self.controller.state.visible_count, 1)
        self.assertIsNone(self.controller.handle_key("Escape"))
        self.assertEqual(self.controller.state.query, "")
        self.assertEqual(self.controller.state.visible_count, 3)

    def test_escape_preserves_category_and_favorites_filters(self):
        self.service.set_favorite("org.nexus.Terminal", True)
        self.controller.set_category("System")
        self.controller.set_favorites_only(True)
        self.controller.set_query("terminal")

        self.assertEqual(self.controller.state.visible_count, 1)
        self.controller.handle_key("Escape")

        self.assertEqual(self.controller.state.query, "")
        self.assertEqual(self.controller.state.category, "System")
        self.assertTrue(self.controller.state.favorites_only)
        self.assertEqual(
            [entry.desktop_id for entry in self.controller.entries],
            ["org.nexus.Terminal"],
        )

    def test_filter_state_rolls_back_when_refresh_fails(self):
        setters = (
            (lambda: self.controller.set_query("terminal"), "query", ""),
            (lambda: self.controller.set_category("System"), "category", "All"),
            (lambda: self.controller.set_favorites_only(True), "favorites_only", False),
        )
        for setter, field, original in setters:
            with self.subTest(field=field):
                before = self.controller.state
                with patch.object(self.service, "list_applications", side_effect=RuntimeError("storage unavailable")):
                    with self.assertRaises(RuntimeError):
                        setter()
                self.assertEqual(getattr(self.controller.state, field), original)
                self.assertEqual(self.controller.state, before)

    def test_clear_filters_skips_catalog_read_when_already_clear(self):
        before = self.controller.entries
        with patch.object(self.service, "list_applications", wraps=self.service.list_applications) as listing:
            entries = self.controller.clear_filters()
        self.assertEqual(entries, before)
        listing.assert_not_called()
    def test_clear_filters_resets_search_category_and_favorites(self):
        self.service.set_favorite("org.nexus.Terminal", True)
        self.controller.set_category("System")
        self.controller.set_favorites_only(True)
        self.controller.set_query("terminal")

        entries = self.controller.clear_filters()

        self.assertEqual(self.controller.state.query, "")
        self.assertEqual(self.controller.state.category, "All")
        self.assertFalse(self.controller.state.favorites_only)
        self.assertEqual(len(entries), 3)
        self.assertEqual(self.controller.state.visible_count, 3)

    def test_clear_filters_rolls_back_all_state_when_refresh_fails(self):
        self.controller.set_category("System")
        self.controller.set_favorites_only(True)
        self.controller.set_query("terminal")
        before = self.controller.state

        with patch.object(self.service, "list_applications", side_effect=RuntimeError("storage unavailable")):
            with self.assertRaises(RuntimeError):
                self.controller.clear_filters()

        self.assertEqual(self.controller.state, before)

    def test_unknown_key_does_not_change_selection(self):
        before = self.controller.selected_entry.desktop_id
        self.assertIsNone(self.controller.handle_key("F1"))
        self.assertEqual(self.controller.selected_entry.desktop_id, before)

    def test_selection_falls_back_when_selected_item_is_filtered_out(self):
        self.controller.move_selection(2)
        self.assertEqual(self.controller.selected_entry.desktop_id, "org.nexus.Terminal")
        self.controller.set_query("editor")
        self.assertEqual(self.controller.selected_entry.desktop_id, "org.nexus.CodeEditor")

    def test_favorite_toggle_without_selection_is_a_noop(self):
        self.controller.set_query("missing")
        self.assertEqual(self.controller.toggle_selected_favorite(), ())
        self.assertEqual(self.service.list_applications(favorites_only=True), [])

    def test_category_filter_can_be_reset(self):
        self.controller.set_category("Development")
        self.assertEqual(self.controller.state.visible_count, 1)
        self.controller.set_category("All")
        self.assertEqual(self.controller.state.visible_count, 3)

    def test_category_filter_is_case_insensitive_and_deduplicated(self):
        service = LauncherService(
            self.apps,
            self.temporary.name,
            categories={
                "org.nexus.CodeEditor": "Development",
                "org.nexus.Terminal": "System",
                "org.nexus.FileManager": "system",
            },
        )
        controller = LauncherController(service)

        self.assertEqual(controller.categories, ("All", "Development", "System"))
        controller.set_category("sYsTeM")
        self.assertEqual(controller.state.category, "System")
        self.assertEqual(
            [entry.desktop_id for entry in controller.entries],
            ["org.nexus.FileManager", "org.nexus.Terminal"],
        )


        before = self.controller.entries
        with patch.object(self.service, "list_applications", wraps=self.service.list_applications) as listing:
            entries = self.controller.set_filters(
                query="", category="All", favorites_only=False
            )
        self.assertEqual(entries, before)
        listing.assert_not_called()
    def test_set_filters_rolls_back_all_values_when_refresh_fails(self):
        before = self.controller.state
        with patch.object(self.service, "list_applications", side_effect=RuntimeError("storage unavailable")):
            with self.assertRaises(RuntimeError):
                self.controller.set_filters(query="terminal", category="System", favorites_only=True)
        self.assertEqual(self.controller.state, before)
    def test_set_filters_rejects_invalid_values_without_mutation(self):
        before = self.controller.state
        invalid = (
            {"query": "x" * 257, "category": "All", "favorites_only": False},
            {"query": "", "category": "missing", "favorites_only": False},
            {"query": "", "category": "All", "favorites_only": 1},
        )
        for values in invalid:
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    self.controller.set_filters(**values)
                self.assertEqual(self.controller.state, before)
    def test_keyboard_navigation_is_bounded(self):
        self.controller.handle_key("ArrowUp")
        self.assertEqual(self.controller.selected_entry.desktop_id, "org.nexus.CodeEditor")
        self.controller.handle_key("End")
        self.assertEqual(self.controller.selected_entry.desktop_id, "org.nexus.Terminal")
        self.controller.handle_key("ArrowDown")
        self.assertEqual(self.controller.selected_entry.desktop_id, "org.nexus.Terminal")
        self.controller.handle_key("Home")
        self.assertEqual(self.controller.selected_entry.desktop_id, "org.nexus.CodeEditor")
    def test_page_navigation_moves_eight_items_and_stays_bounded(self):
        apps = {f"org.example.App{index:02d}": ("/usr/bin/true",) for index in range(12)}
        service = LauncherService(apps, self.temporary.name)
        controller = LauncherController(service)
        controller.handle_key("PageDown")
        self.assertEqual(controller.selected_entry.desktop_id, "org.example.App08")
        controller.handle_key("PageDown")
        self.assertEqual(controller.selected_entry.desktop_id, "org.example.App11")
        controller.handle_key("PageUp")
        self.assertEqual(controller.selected_entry.desktop_id, "org.example.App03")
        controller.handle_key("Home")
        controller.handle_key("PageUp")
        self.assertEqual(controller.selected_entry.desktop_id, "org.example.App00")
    def test_page_navigation_rejects_invalid_parameters(self):
        with self.assertRaises(ValueError):
            self.controller.move_selection_page(0)
        with self.assertRaises(ValueError):
            self.controller.move_selection_page(1, 0)
        with self.assertRaises(ValueError):
            self.controller.move_selection_page(True)
    def test_explicit_selection_tracks_the_visible_application(self):
        selected = self.controller.select_entry("org.nexus.Terminal")
        self.assertEqual(selected.desktop_id, "org.nexus.Terminal")
        self.assertEqual(self.controller.activate_selected(), "org.nexus.Terminal")
        with self.assertRaises(ValueError):
            self.controller.select_entry("org.unknown.App")
    def test_enter_returns_id_without_executing(self):
        self.assertEqual(self.controller.handle_key("Enter"), "org.nexus.CodeEditor")
    def test_search_matches_application_category(self):
        entries = self.controller.set_query("development")
        self.assertEqual(
            [entry.desktop_id for entry in entries],
            ["org.nexus.CodeEditor"],
        )
        self.controller.set_query("")
        self.controller.set_category("System")
        self.assertEqual(
            [entry.desktop_id for entry in self.controller.entries],
            ["org.nexus.FileManager", "org.nexus.Terminal"],
        )
        self.controller.set_query("terminal")
        self.assertEqual(
            [entry.desktop_id for entry in self.controller.entries],
            ["org.nexus.Terminal"],
        )
    def test_selection_is_preserved_when_possible(self):
        self.controller.move_selection(1)
        selected_id = self.controller.selected_entry.desktop_id
        self.controller.set_query("org.nexus")
        self.assertEqual(self.controller.selected_entry.desktop_id, selected_id)
    def test_favorite_toggle_and_filter(self):
        self.controller.handle_key("End")
        self.controller.toggle_selected_favorite()
        self.assertTrue(self.service.list_applications(favorites_only=True)[0].favorite)
        self.controller.set_favorites_only(True)
        self.assertEqual(len(self.controller.entries), 1)
        self.assertTrue(self.controller.entries[0].favorite)
    def test_removing_selected_favorite_keeps_selection_valid(self):
        self.service.set_favorite("org.nexus.Terminal", True)
        self.service.set_favorite("org.nexus.FileManager", True)
        self.controller.set_favorites_only(True)
        self.controller.select_entry("org.nexus.Terminal")
        self.controller.toggle_selected_favorite()
        self.assertEqual(
            [entry.desktop_id for entry in self.controller.entries],
            ["org.nexus.FileManager"],
        )
        self.assertEqual(
            self.controller.state.selected_desktop_id,
            "org.nexus.FileManager",
        )
        self.assertEqual(self.controller.activate_selected(), "org.nexus.FileManager")
    def test_favorite_toggle_rolls_back_persistence_when_refresh_fails(self):
        selected = self.controller.selected_entry
        self.assertFalse(selected.favorite)
        before = self.controller.state
        with patch.object(
            self.service,
            "list_applications",
            side_effect=RuntimeError("catalog temporarily unavailable"),
        ):
            with self.assertRaises(RuntimeError):
                self.controller.toggle_selected_favorite()
        self.assertFalse(
            self.service.list_applications()[0].favorite
        )
        self.assertEqual(self.controller.state, before)
    def test_empty_results_are_safe(self):
        self.controller.set_query("no-such-application")
        self.assertIsNone(self.controller.selected_entry)
        self.assertIsNone(self.controller.handle_key("Enter"))
        self.assertIsNone(self.controller.handle_key("ArrowDown"))
        self.assertIsNone(self.controller.select_last())
    def test_search_rejects_oversized_query_without_changing_state(self):
        self.controller.set_query("terminal")
        before = self.controller.state
        with self.assertRaises(ValueError):
            self.controller.set_query("x" * 257)
        self.assertEqual(self.controller.state, before)
        with self.assertRaises(ValueError):
            self.service.list_applications("x" * 257)
    def test_invalid_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            self.controller.set_query(None)
        with self.assertRaises(ValueError):
            self.controller.set_category("Unknown")
        with self.assertRaises(ValueError):
            self.controller.set_favorites_only(1)
        with self.assertRaises(ValueError):
            self.controller.move_selection(True)
    def test_escape_clears_search_and_restores_visible_applications(self):
        self.controller.set_query("terminal")
        self.assertEqual(self.controller.state.visible_count, 1)
        self.assertIsNone(self.controller.handle_key("Escape"))
        self.assertEqual(self.controller.state.query, "")
        self.assertEqual(self.controller.state.visible_count, 3)
    def test_escape_preserves_category_and_favorites_filters(self):
        self.service.set_favorite("org.nexus.Terminal", True)
        self.controller.set_category("System")
        self.controller.set_favorites_only(True)
        self.controller.set_query("terminal")
        self.assertEqual(self.controller.state.visible_count, 1)
        self.controller.handle_key("Escape")
        self.assertEqual(self.controller.state.query, "")
        self.assertEqual(self.controller.state.category, "System")
        self.assertTrue(self.controller.state.favorites_only)
        self.assertEqual(
            [entry.desktop_id for entry in self.controller.entries],
            ["org.nexus.Terminal"],
        )
    def test_filter_state_rolls_back_when_refresh_fails(self):
        setters = (
            (lambda: self.controller.set_query("terminal"), "query", ""),
            (lambda: self.controller.set_category("System"), "category", "All"),
            (lambda: self.controller.set_favorites_only(True), "favorites_only", False),
        )
        for setter, field, original in setters:
            with self.subTest(field=field):
                before = self.controller.state
                with patch.object(self.service, "list_applications", side_effect=RuntimeError("storage unavailable")):
                    with self.assertRaises(RuntimeError):
                        setter()
                self.assertEqual(getattr(self.controller.state, field), original)
                self.assertEqual(self.controller.state, before)
    def test_clear_filters_resets_search_category_and_favorites(self):
        self.service.set_favorite("org.nexus.Terminal", True)
        self.controller.set_category("System")
        self.controller.set_favorites_only(True)
        self.controller.set_query("terminal")
        entries = self.controller.clear_filters()
        self.assertEqual(self.controller.state.query, "")
        self.assertEqual(self.controller.state.category, "All")
        self.assertFalse(self.controller.state.favorites_only)
        self.assertEqual(len(entries), 3)
        self.assertEqual(self.controller.state.visible_count, 3)
    def test_clear_filters_rolls_back_all_state_when_refresh_fails(self):
        self.controller.set_category("System")
        self.controller.set_favorites_only(True)
        self.controller.set_query("terminal")
        before = self.controller.state
        with patch.object(self.service, "list_applications", side_effect=RuntimeError("storage unavailable")):
            with self.assertRaises(RuntimeError):
                self.controller.clear_filters()
        self.assertEqual(self.controller.state, before)
    def test_unknown_key_does_not_change_selection(self):
        before = self.controller.selected_entry.desktop_id
        self.assertIsNone(self.controller.handle_key("F1"))
        self.assertEqual(self.controller.selected_entry.desktop_id, before)
    def test_selection_falls_back_when_selected_item_is_filtered_out(self):
        self.controller.move_selection(2)
        self.assertEqual(self.controller.selected_entry.desktop_id, "org.nexus.Terminal")
        self.controller.set_query("editor")
        self.assertEqual(self.controller.selected_entry.desktop_id, "org.nexus.CodeEditor")
    def test_favorite_toggle_without_selection_is_a_noop(self):
        self.controller.set_query("missing")
        self.assertEqual(self.controller.toggle_selected_favorite(), ())
        self.assertEqual(self.service.list_applications(favorites_only=True), [])
    def test_category_filter_can_be_reset(self):
        self.controller.set_category("Development")
        self.assertEqual(self.controller.state.visible_count, 1)
        self.controller.set_category("All")
        self.assertEqual(self.controller.state.visible_count, 3)
    def test_category_filter_is_case_insensitive_and_deduplicated(self):
        service = LauncherService(
            self.apps,
            self.temporary.name,
            categories={
                "org.nexus.CodeEditor": "Development",
                "org.nexus.Terminal": "System",
                "org.nexus.FileManager": "system",
            },
        )
        controller = LauncherController(service)
        self.assertEqual(controller.categories, ("All", "Development", "System"))
        controller.set_category("sYsTeM")
        self.assertEqual(controller.state.category, "System")
        self.assertEqual(
            [entry.desktop_id for entry in controller.entries],
            ["org.nexus.FileManager", "org.nexus.Terminal"],
        )
    def test_category_aliases_are_deduplicated_and_selectable_across_keyboards(self):
        service = LauncherService(
            self.apps,
            self.temporary.name,
            categories={
                "org.nexus.CodeEditor": "یادداشت‌ها",
                "org.nexus.Terminal": "يادداشت‌ها",
                "org.nexus.FileManager": "System",
            },
        )
        controller = LauncherController(service)

        self.assertEqual(len(controller.categories), 3)
        self.assertEqual(
            len({normalize_search_text(value) for value in controller.categories}), 3
        )
        entries = controller.set_category("يادداشت‌ها")
        self.assertEqual(
            normalize_search_text(controller.state.category),
            normalize_search_text("یادداشت‌ها"),
        )
        self.assertEqual(
            {entry.desktop_id for entry in entries},
            {"org.nexus.CodeEditor", "org.nexus.Terminal"},
        )
    def test_refresh_preserves_category_across_unicode_label_variant_changes(self):
        service = LauncherService(
            self.apps,
            self.temporary.name,
            categories={
                "org.nexus.CodeEditor": "یادداشت‌ها",
                "org.nexus.Terminal": "System",
                "org.nexus.FileManager": "System",
            },
        )
        controller = LauncherController(service)
        controller.set_category("یادداشت‌ها")

        service._categories["org.nexus.CodeEditor"] = "يادداشت‌ها"
        entries = controller.refresh()

        self.assertEqual(controller.state.category, "يادداشت‌ها")
        self.assertEqual(
            [entry.desktop_id for entry in entries],
            ["org.nexus.CodeEditor"],
        )


if __name__ == "__main__":
    unittest.main()
