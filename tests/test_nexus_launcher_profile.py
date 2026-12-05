from __future__ import annotations

import json
import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "profiles" / "labwc" / "includes.chroot"


class NexusLauncherProfileTests(unittest.TestCase):
    def test_launcher_entrypoint_is_valid_python(self):
        path = PROFILE / "usr/lib/nexus-shell/nexus-launcher.py"
        source = path.read_text(encoding="utf-8")
        ast.parse(source, filename=str(path))
        self.assertIn("No applications found", source)
        self.assertIn("Gdk.KEY_f", source)
        self.assertIn("Gdk.KEY_l", source)
        self.assertIn("Gdk.KEY_d", source)
        self.assertIn("Gdk.KEY_Home", source)
        self.assertIn("Gdk.KEY_End", source)
        self.assertIn("# First Escape clears an active search; a second closes the launcher.", source)
        self.assertIn("if self.search.get_text():", source)
        self.assertIn('self.search.set_text("")', source)
        self.assertIn("self.search.grab_focus()", source)
        self.assertIn('self.listbox.connect("key-press-event", self._on_list_key_press)', source)
        self.assertIn("def _on_list_key_press", source)
        self.assertIn("Gdk.KEY_Page_Up", source)
        self.assertIn("Gdk.KEY_Page_Down", source)
        self.assertIn("def _make_icon", source)
        self.assertIn("row.get_accessible().set_name", source)
        self.assertIn("row.set_tooltip_text", source)
        self.assertIn("self.favorite_button.set_tooltip_text", source)
        self.assertIn("self.search.get_accessible().set_name(_ui_text(\"search\"))", source)
        self.assertIn("self.category.get_accessible().set_name(_ui_text(\"category_filter\"))", source)
        self.assertIn("self.favorites.get_accessible().set_name(_ui_text(\"favorites\"))", source)
        self.assertIn("clear_filters_button.get_accessible().set_name(_ui_text(\"clear_filters\"))", source)
        self.assertIn("self.listbox.get_accessible().set_name(_ui_text(\"applications\"))", source)
        self.assertIn("self.favorite_button.get_accessible().set_name(_ui_text(\"favorite_tooltip\"))", source)
        self.assertIn("self.favorite_button.get_accessible().set_name(_ui_text(\"favorite_remove\"))", source)
        self.assertIn("self.favorite_button.get_accessible().set_name(_ui_text(\"favorite_add\"))", source)
        self.assertIn("launch_button.get_accessible().set_name(_ui_text(\"open\"))", source)
        self.assertIn('getattr(row, "desktop_id", None)', source)
        self.assertIn("self.listbox.unselect_all()", source)
        self.assertIn("def _launch_row(self, _listbox, row)", source)
        self.assertIn("getattr(row, \"desktop_id\", None) if row is not None else None", source)
        self.assertIn("item.desktop_id == desktop_id", source)
        self.assertIn("if entry is None:", source)
        self.assertIn("self.controller.set_filters(", source)
        self.assertIn("return", source[source.index("def _launch_id"):source.index("def _on_list_key_press")])
        self.assertIn("item for item in self.controller.entries", source)
        self.assertIn('_ui_text("opening", name=entry.name)', source)
        self.assertIn("if entry is None:", source)

    def test_launcher_reuses_window_on_application_reactivation(self):
        path = PROFILE / "usr/lib/nexus-shell/nexus-launcher.py"
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        launcher = next(node for node in tree.body
                        if isinstance(node, ast.ClassDef) and node.name == "NexusLauncher")
        activate = next(node for node in launcher.body
                        if isinstance(node, ast.FunctionDef) and node.name == "do_activate")
        source = path.read_text(encoding="utf-8")
        self.assertIn("self.window = None", source)
        self.assertIn('self.window.connect("destroy", self._on_window_destroyed)', source)
        self.assertIn("def _on_window_destroyed(self, window)", source)
        reuse = next(index for index, node in enumerate(activate.body)
                     if isinstance(node, ast.If) and isinstance(node.test, ast.Compare)
                     and isinstance(node.test.left, ast.Attribute)
                     and node.test.left.attr == "window")
        creation = next(index for index, node in enumerate(activate.body)
                        if isinstance(node, ast.Assign)
                        and any(isinstance(target, ast.Attribute) and target.attr == "window"
                                for target in node.targets)
                        and isinstance(node.value, ast.Call)
                        and isinstance(node.value.func, ast.Attribute)
                        and node.value.func.attr == "ApplicationWindow")
        self.assertLess(reuse, creation)
        reuse_block = activate.body[reuse]
        self.assertTrue(any(isinstance(node, ast.Expr)
                            and isinstance(node.value, ast.Call)
                            and isinstance(node.value.func, ast.Attribute)
                            and node.value.func.attr == "present"
                            for node in reuse_block.body))
        self.assertTrue(any(isinstance(node, ast.Return) for node in reuse_block.body))

    def test_launcher_has_persian_ui_translations_and_english_fallback(self):
        path = PROFILE / "usr/lib/nexus-shell/nexus-launcher.py"
        source = path.read_text(encoding="utf-8")
        ast.parse(source, filename=str(path))
        self.assertIn('_UI_TRANSLATIONS = {', source)
        self.assertIn('"favorites": "علاقه‌مندی‌ها"', source)
        self.assertIn('"ar": {', source)
        self.assertIn('"favorites": "المفضلة"', source)
        self.assertIn('"de": {', source)
        self.assertIn('"favorites": "Favoriten"', source)
        self.assertIn('"empty": "Keine Anwendungen gefunden"', source)
        self.assertIn('"category_development": "Entwicklung"', source)
        self.assertIn('"empty": "لم يتم العثور على تطبيقات"', source)
        self.assertIn('"category_development": "التطوير"', source)
        self.assertIn('"empty": "برنامه‌ای پیدا نشد"', source)
        self.assertIn("def _ui_text(key: str, locale_name: str | None = None", source)
        self.assertIn("translations.get(key, english[key])", source)
        self.assertIn('self.search.set_placeholder_text(_ui_text("search"))', source)
        self.assertIn('Gtk.CheckButton(label=_ui_text("favorites"))', source)
        self.assertIn('"category_all": "همهٔ برنامه‌ها"', source)
        self.assertIn('"category_development": "توسعه"', source)
        for translated in (
            "category_audio_video", "category_education", "category_games",
            "category_graphics", "category_internet", "category_office",
            "category_science", "category_settings", "category_other",
        ):
            self.assertIn(f'"{translated}"', source)
        self.assertIn('"Audio & Video": "category_audio_video"', source)
        self.assertIn('"Utilities": "category_utility"', source)
        self.assertIn("value: _ui_text(key) if key else value", source)
        self.assertIn('self._category_values[label] = value', source)
        self.assertIn("self.controller.set_filters(", source)
        self.assertIn("favorites_only=self.favorites.get_active()", source)
        self.assertIn("query=self.search.get_text()", source)
        self.assertIn("category=category_value", source)
    def test_launcher_translations_behave_for_all_supported_languages(self):
        path = PROFILE / "usr/lib/nexus-shell/nexus-launcher.py"
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        translation_nodes = [
            node for node in tree.body
            if isinstance(node, (ast.Assign, ast.FunctionDef))
            and (
                isinstance(node, ast.FunctionDef) and node.name == "_ui_text"
                or isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name) and target.id == "_UI_TRANSLATIONS"
                        for target in node.targets)
            )
        ]
        namespace = {"locale_language": lambda locale_name=None: (locale_name or "en").split("_", 1)[0].split("-", 1)[0].lower()}
        exec(compile(ast.Module(body=translation_nodes, type_ignores=[]), str(path), "exec"), namespace)
        translate = namespace["_ui_text"]
        translations = namespace["_UI_TRANSLATIONS"]
        self.assertEqual(set(translations), {"de", "fa", "ar"})
        for language, expected in (
            ("de_DE.UTF-8", "Favoriten"),
            ("fa_IR.UTF-8", "علاقه‌مندی‌ها"),
            ("ar_EG", "المفضلة"),
        ):
            with self.subTest(locale=language):
                self.assertEqual(translate("favorites", language), expected)
        self.assertEqual(translate("count_many", "de_DE", count=7), "7 Anwendungen")
        self.assertEqual(translate("opening", "fa_IR", name="Editor"), "در حال باز کردن Editor")
        self.assertEqual(translate("search", "fr_FR"), "Search applications…")
        self.assertEqual(translate("category_development", "de"), "Entwicklung")
        self.assertEqual(translate("category_development", "fa"), "توسعه")
        self.assertEqual(translate("category_development", "ar"), "التطوير")
        self.assertEqual(translate("category_filter", "de"), "Anwendungskategorie")
        self.assertEqual(translate("category_filter", "fa"), "دسته‌بندی برنامه‌ها")
        self.assertEqual(translate("category_filter", "ar"), "فئة التطبيق")
        self.assertEqual(translate("category_filter", "en"), "Application category")
        self.assertEqual(translate("applications", "de"), "Anwendungen")
        self.assertEqual(translate("applications", "fa"), "برنامه‌ها")
        self.assertEqual(translate("applications", "ar"), "التطبيقات")
        self.assertEqual(translate("applications", "en"), "Applications")

    def test_launcher_exposes_localized_clear_filters_control(self):
        path = PROFILE / "usr/lib/nexus-shell/nexus-launcher.py"
        source = path.read_text(encoding="utf-8")
        self.assertIn('Gtk.Button(label=_ui_text("clear_filters"))', source)
        self.assertIn('clear_filters_button.connect("clicked", self._clear_filters)', source)
        self.assertIn('self.controller.clear_filters()', source)
        self.assertIn('handler_block_by_func(self._refresh)', source)
        tree = ast.parse(source, filename=str(path))
        namespace = {"locale_language": lambda locale_name=None: (locale_name or "en").split("_", 1)[0].split("-", 1)[0].lower()}
        translation_nodes = [
            node for node in tree.body
            if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "_UI_TRANSLATIONS"
                for target in node.targets
            ) or isinstance(node, ast.FunctionDef) and node.name == "_ui_text"
        ]
        exec(compile(ast.Module(body=translation_nodes, type_ignores=[]), str(path), "exec"), namespace)
        translate = namespace["_ui_text"]
        self.assertEqual(translate("clear_filters", "de"), "Filter zurücksetzen")
        self.assertEqual(translate("clear_filters", "fa"), "پاک‌کردن فیلترها")
        self.assertEqual(translate("clear_filters", "ar"), "مسح عوامل التصفية")
        self.assertEqual(translate("clear_filters", "en"), "Clear filters")
    def test_launcher_translation_templates_require_all_format_values(self):
        path = PROFILE / "usr/lib/nexus-shell/nexus-launcher.py"
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        nodes = [node for node in tree.body if
                 (isinstance(node, ast.Assign) and any(
                     isinstance(target, ast.Name) and target.id == "_UI_TRANSLATIONS"
                     for target in node.targets)) or
                 (isinstance(node, ast.FunctionDef) and node.name == "_ui_text")]
        namespace = {"locale_language": lambda locale_name=None: (locale_name or "en").split("_", 1)[0].lower()}
        exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), "exec"), namespace)
        for language, messages in namespace["_UI_TRANSLATIONS"].items():
            with self.subTest(language=language):
                self.assertEqual(namespace["_ui_text"]("count_many", language, count=3),
                                 messages["count_many"].format(count=3))
                self.assertEqual(namespace["_ui_text"]("opening", language, name="Terminal"),
                                 messages["opening"].format(name="Terminal"))
    def test_translation_catalogs_match_english_keys_and_format_fields(self):
        from string import Formatter

        path = PROFILE / "usr/lib/nexus-shell/nexus-launcher.py"
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        catalogs_node = next(
            node.value for node in tree.body
            if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "_UI_TRANSLATIONS"
                    for target in node.targets)
        )
        function = next(node for node in tree.body
                        if isinstance(node, ast.FunctionDef) and node.name == "_ui_text")
        english_node = next(
            node.value for node in function.body
            if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "english"
                    for target in node.targets)
        )
        catalogs = ast.literal_eval(catalogs_node)
        english = ast.literal_eval(english_node)
        formatter = Formatter()
        self.assertTrue(english)
        for language, messages in catalogs.items():
            with self.subTest(language=language):
                self.assertEqual(set(messages), set(english))
                for key, source_text in english.items():
                    translated_text = messages[key]
                    source_fields = {field for _, field, _, _ in formatter.parse(source_text) if field}
                    translated_fields = {field for _, field, _, _ in formatter.parse(translated_text) if field}
                    self.assertEqual(translated_fields, source_fields, key)
    def test_launcher_sets_direction_from_rtl_locale(self):
        path = PROFILE / "usr/lib/nexus-shell/nexus-launcher.py"
        source = path.read_text(encoding="utf-8")
        self.assertIn("from nexus.desktop.locale import is_rtl_locale", source)
        self.assertIn("def _desktop_text_direction", source)
        self.assertIn("self.window.set_direction(_desktop_text_direction())", source)
        self.assertIn("Gtk.TextDirection.RTL", source)
        self.assertIn("Gtk.TextDirection.LTR", source)
        self.assertIn("def _desktop_text_alignment", source)
        self.assertIn("return text_alignment(locale_name)", source)
        self.assertIn("name.set_xalign(_desktop_text_alignment())", source)
        self.assertIn("detail.set_xalign(_desktop_text_alignment())", source)
        self.assertIn("title.set_xalign(_desktop_text_alignment())", source)
        self.assertIn("subtitle.set_xalign(_desktop_text_alignment())", source)
        self.assertIn("self.status.set_xalign(_desktop_text_alignment())", source)
        self.assertIn("empty_label.set_xalign(_desktop_text_alignment())", source)

    def test_profile_catalog_is_small_fixed_argv_data(self):
        path = PROFILE / "usr/share/nexus/applications.json"
        catalog = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(catalog["version"], 1)
        self.assertEqual(set(catalog), {"version", "applications"})
        self.assertEqual(
            catalog["applications"],
            {
                "firefox-esr": ["/usr/bin/firefox-esr"],
                "thunar": ["/usr/bin/thunar"],
                "foot": ["/usr/bin/foot"],
                "htop": ["/usr/bin/htop"],
                "nm-connection-editor": ["/usr/bin/nm-connection-editor"],
                "alsamixer": ["/usr/bin/foot", "-e", "/usr/bin/alsamixer"],
            },
        )
        for desktop_id, argv in catalog["applications"].items():
            self.assertRegex(desktop_id, r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
            self.assertIsInstance(argv, list)
            self.assertTrue(argv)
            self.assertTrue(argv[0].startswith("/"))
            self.assertTrue(all(isinstance(part, str) and part for part in argv))

    def test_candidate_uses_owned_gtk_launcher_not_wofi(self):
        packages = (ROOT / "profiles/labwc/packages.list.chroot").read_text()
        self.assertIn("python3-gi", packages)
        self.assertIn("gir1.2-gtk-3.0", packages)
        self.assertNotRegex(packages, r"(?m)^wofi$")
        for package in ("htop", "network-manager-gnome", "alsa-utils"):
            self.assertIn(package, packages.splitlines())

        command = (PROFILE / "usr/lib/nexus-shell/nexus-shell.py").read_text()
        self.assertIn("nexus-launcher.py", command)
        self.assertNotIn('"--show", "drun"', command)
        menu = (PROFILE / "etc/skel/.config/labwc/menu.xml").read_text()
        self.assertIn("nexus-shell.py launcher", menu)
        self.assertNotIn("wofi", menu)

    def test_installed_launcher_runtime_matches_tested_sources(self):
        pairs = (
            "nexus/__init__.py",
            "nexus/desktop/__init__.py",
            "nexus/desktop/preferences.py",
            "nexus/desktop/desktop_entries.py",
            "nexus/desktop/launcher.py",
            "nexus/desktop/search.py",
            "nexus/desktop/locale.py",
            "nexus/desktop/launcher_controller.py",
            "nexus/desktop/launcher_runtime.py",
            "nexus/intelligence/__init__.py",
            "nexus/intelligence/action_broker.py",
            "nexus/intelligence/application_catalog.py",
        )
        for relative in pairs:
            source = (ROOT / relative).read_bytes()
            installed = (PROFILE / "usr/lib/python3/dist-packages" / relative).read_bytes()
            self.assertEqual(installed, source, relative)


if __name__ == "__main__":
    unittest.main()
