#!/usr/bin/python3
"""First-party GTK application launcher for the Nexus desktop."""
from __future__ import annotations

import json
import os
import sys

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gio, Gtk

from nexus.desktop.launcher_controller import LauncherController
from nexus.desktop.locale import is_rtl_locale, locale_language, text_alignment
from nexus.desktop.launcher_runtime import create_system_launcher
from nexus.intelligence.action_broker import ActionError, create_default_broker
from nexus.intelligence.application_catalog import load_trusted_catalog


_UI_TRANSLATIONS = {
    "de": {
        "subtitle": "Anwendung finden",
        "applications": "Anwendungen",
        "search": "Anwendungen suchen…",
        "favorites": "Favoriten",
        "clear_filters": "Filter zurücksetzen",
        "category_filter": "Anwendungskategorie",
        "category_all": "Alle",
        "category_development": "Entwicklung",
        "category_audio_video": "Audio & Video",
        "category_education": "Bildung",
        "category_games": "Spiele",
        "category_graphics": "Grafik",
        "category_internet": "Internet",
        "category_office": "Büro",
        "category_science": "Wissenschaft",
        "category_settings": "Einstellungen",
        "category_system": "System",
        "category_utility": "Dienstprogramme",
        "category_other": "Sonstiges",
        "status_hint": "Anwendung auswählen · Enter zum Öffnen",
        "favorite_add": "☆  Zu Favoriten hinzufügen",
        "favorite_remove": "★  Aus Favoriten entfernen",
        "favorite_tooltip": "Ausgewählte Anwendung zu Favoriten hinzufügen oder entfernen",
        "open": "Öffnen",
        "empty": "Keine Anwendungen gefunden",
        "count_one": "1 Anwendung",
        "count_many": "{count} Anwendungen",
        "opening": "{name} wird geöffnet",
        "open_error": "Anwendung konnte nicht geöffnet werden: {error}",
        "startup_error": "Nexus Launcher konnte nicht gestartet werden",
    },
    "fa": {
        "subtitle": "یافتن برنامه",
        "applications": "برنامه‌ها",
        "search": "جست‌وجوی برنامه‌ها…",
        "favorites": "علاقه‌مندی‌ها",
        "clear_filters": "پاک‌کردن فیلترها",
        "category_filter": "دسته‌بندی برنامه‌ها",
        "category_all": "همهٔ برنامه‌ها",
        "category_development": "توسعه",
        "category_audio_video": "صوتی و تصویری",
        "category_education": "آموزشی",
        "category_games": "بازی‌ها",
        "category_graphics": "گرافیک",
        "category_internet": "اینترنت",
        "category_office": "اداری",
        "category_science": "علوم",
        "category_settings": "تنظیمات",
        "category_system": "سیستم",
        "category_utility": "ابزارها",
        "category_other": "سایر",
        "status_hint": "یک برنامه انتخاب کنید · برای اجرا Enter را بزنید",
        "favorite_add": "☆  افزودن به علاقه‌مندی‌ها",
        "favorite_remove": "★  حذف از علاقه‌مندی‌ها",
        "favorite_tooltip": "افزودن یا حذف برنامه انتخاب‌شده از علاقه‌مندی‌ها",
        "open": "باز کردن",
        "empty": "برنامه‌ای پیدا نشد",
        "count_one": "۱ برنامه",
        "count_many": "{count} برنامه",
        "opening": "در حال باز کردن {name}",
        "open_error": "باز کردن برنامه ممکن نشد: {error}",
        "startup_error": "لانچر Nexus اجرا نشد",
    },
    "ar": {
        "subtitle": "العثور على تطبيق",
        "applications": "التطبيقات",
        "search": "البحث عن التطبيقات…",
        "favorites": "المفضلة",
        "clear_filters": "مسح عوامل التصفية",
        "category_filter": "فئة التطبيق",
        "category_all": "الكل",
        "category_development": "التطوير",
        "category_audio_video": "الصوت والفيديو",
        "category_education": "التعليم",
        "category_games": "الألعاب",
        "category_graphics": "الرسومات",
        "category_internet": "الإنترنت",
        "category_office": "المكتب",
        "category_science": "العلوم",
        "category_settings": "الإعدادات",
        "category_system": "النظام",
        "category_utility": "الأدوات",
        "category_other": "أخرى",
        "status_hint": "اختر تطبيقًا · اضغط Enter للفتح",
        "favorite_add": "☆  إضافة إلى المفضلة",
        "favorite_remove": "★  إزالة من المفضلة",
        "favorite_tooltip": "إضافة التطبيق المحدد إلى المفضلة أو إزالته منها",
        "open": "فتح",
        "empty": "لم يتم العثور على تطبيقات",
        "count_one": "تطبيق واحد",
        "count_many": "{count} تطبيقات",
        "opening": "جارٍ فتح {name}",
        "open_error": "تعذر فتح التطبيق: {error}",
        "startup_error": "تعذر تشغيل مشغّل Nexus",
    },
}


def _ui_text(key: str, locale_name: str | None = None, **values) -> str:
    """Return a translated launcher label, falling back to English."""
    language = locale_language(locale_name)
    translations = _UI_TRANSLATIONS.get(language, {})
    english = {
        "subtitle": "Find an application",
        "applications": "Applications",
        "search": "Search applications…",
        "favorites": "Favorites",
        "clear_filters": "Clear filters",
        "category_filter": "Application category",
        "category_all": "All",
        "category_development": "Development",
        "category_audio_video": "Audio & Video",
        "category_education": "Education",
        "category_games": "Games",
        "category_graphics": "Graphics",
        "category_internet": "Internet",
        "category_office": "Office",
        "category_science": "Science",
        "category_settings": "Settings",
        "category_system": "System",
        "category_utility": "Utilities",
        "category_other": "Other",
        "status_hint": "Select an application · Enter to open",
        "favorite_add": "☆  Add favorite",
        "favorite_remove": "★  Remove favorite",
        "favorite_tooltip": "Add or remove the selected application from favorites",
        "open": "Open",
        "empty": "No applications found",
        "count_one": "1 application",
        "count_many": "{count} applications",
        "opening": "Opening {name}",
        "open_error": "Could not open application: {error}",
        "startup_error": "Nexus Launcher could not start",
    }
    return translations.get(key, english[key]).format(**values)


def _desktop_text_direction(locale_name: str | None = None):
    """Choose GTK text direction from the active desktop locale."""
    return Gtk.TextDirection.RTL if is_rtl_locale(locale_name) else Gtk.TextDirection.LTR


def _desktop_text_alignment(locale_name: str | None = None) -> float:
    """Align row labels toward the reading start edge for the active locale."""
    return text_alignment(locale_name)

class NexusLauncher(Gtk.Application):
    def __init__(self) -> None:
        super().__init__(application_id="org.nexus.Launcher",
                         flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.service = None
        self.controller = None
        self.broker = None
        self.rows = {}
        self.window = None

    def do_activate(self) -> None:
        if self.service is None:
            try:
                catalog = load_trusted_catalog()
                self.service = create_system_launcher()
                self.controller = LauncherController(self.service)
                self.broker = create_default_broker(applications=catalog)
            except (OSError, ValueError, ActionError) as exc:
                self._show_startup_error(str(exc))
                return

        # Gtk.Application may reactivate this process when Super+D is pressed
        # again. Reuse the current window instead of creating duplicates.
        if self.window is not None:
            self.window.present()
            return

        self.window = Gtk.ApplicationWindow(application=self)
        self.window.connect("destroy", self._on_window_destroyed)
        self.window.set_title("Nexus Launcher")
        self.window.set_default_size(820, 570)
        self.window.set_position(Gtk.WindowPosition.CENTER)
        self.window.set_direction(_desktop_text_direction())
        self.window.connect("key-press-event", self._on_key_press)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        outer.set_border_width(22)
        self.window.add(outer)

        heading = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        mark = Gtk.Label()
        mark.set_markup('<span size="xx-large" weight="bold">N</span>')
        heading.pack_start(mark, False, False, 0)
        title_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        title = Gtk.Label()
        title.set_markup('<span size="x-large" weight="bold">Nexus</span>')
        title.set_halign(Gtk.Align.START)
        title.set_xalign(_desktop_text_alignment())
        subtitle = Gtk.Label(label=_ui_text("subtitle"))
        subtitle.get_style_context().add_class("dim-label")
        subtitle.set_halign(Gtk.Align.START)
        subtitle.set_xalign(_desktop_text_alignment())
        title_box.pack_start(title, False, False, 0)
        title_box.pack_start(subtitle, False, False, 0)
        heading.pack_start(title_box, True, True, 0)
        outer.pack_start(heading, False, False, 0)

        self.search = Gtk.SearchEntry()
        self.search.set_placeholder_text(_ui_text("search"))
        self.search.get_accessible().set_name(_ui_text("search"))
        self.search.connect("search-changed", self._refresh)
        self.search.connect("activate", self._launch_selected)
        outer.pack_start(self.search, False, False, 0)

        filters = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.category = Gtk.ComboBoxText()
        self._category_values = {}
        category_translation_keys = {
            "All": "category_all",
            "Development": "category_development",
            "Audio & Video": "category_audio_video",
            "Education": "category_education",
            "Games": "category_games",
            "Graphics": "category_graphics",
            "Internet": "category_internet",
            "Office": "category_office",
            "Science": "category_science",
            "Settings": "category_settings",
            "System": "category_system",
            "Utilities": "category_utility",
            "Other": "category_other",
        }
        category_labels = {
            value: _ui_text(key) if key else value
            for value, key in category_translation_keys.items()
        }
        for value in self.controller.categories:
            label = category_labels.get(value, value)
            self._category_values[label] = value
            self.category.append_text(label)
        self.category.set_active(0)
        self.category.get_accessible().set_name(_ui_text("category_filter"))
        self.category.connect("changed", self._refresh)
        filters.pack_start(self.category, True, True, 0)
        self.favorites = Gtk.CheckButton(label=_ui_text("favorites"))
        self.favorites.get_accessible().set_name(_ui_text("favorites"))
        self.favorites.connect("toggled", self._refresh)
        filters.pack_start(self.favorites, False, False, 0)
        clear_filters_button = Gtk.Button(label=_ui_text("clear_filters"))
        clear_filters_button.get_accessible().set_name(_ui_text("clear_filters"))
        clear_filters_button.connect("clicked", self._clear_filters)
        filters.pack_start(clear_filters_button, False, False, 0)
        outer.pack_start(filters, False, False, 0)

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_min_content_height(300)
        self.listbox = Gtk.ListBox()
        self.listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.listbox.get_accessible().set_name(_ui_text("applications"))
        self.listbox.set_activate_on_single_click(False)
        self.listbox.connect("row-activated", self._launch_row)
        self.listbox.connect("row-selected", self._on_row_selected)
        self.listbox.connect("key-press-event", self._on_list_key_press)
        scroller.add(self.listbox)
        outer.pack_start(scroller, True, True, 0)

        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.status = Gtk.Label(label=_ui_text("status_hint"))
        self.status.set_halign(Gtk.Align.START)
        self.status.set_xalign(_desktop_text_alignment())
        self.status.get_style_context().add_class("dim-label")
        footer.pack_start(self.status, True, True, 0)
        self.favorite_button = Gtk.Button(label=_ui_text("favorite_add"))
        self.favorite_button.set_tooltip_text(_ui_text("favorite_tooltip"))
        self.favorite_button.get_accessible().set_name(_ui_text("favorite_tooltip"))
        self.favorite_button.connect("clicked", self._toggle_favorite)
        footer.pack_start(self.favorite_button, False, False, 0)
        launch_button = Gtk.Button(label=_ui_text("open"))
        launch_button.get_accessible().set_name(_ui_text("open"))
        launch_button.get_style_context().add_class("suggested-action")
        launch_button.connect("clicked", self._launch_selected)
        footer.pack_start(launch_button, False, False, 0)
        outer.pack_start(footer, False, False, 0)

        self._install_style()
        self.window.show_all()
        self._refresh()

    def _on_window_destroyed(self, window) -> None:
        """Allow a later application activation to create a fresh window."""
        if self.window is window:
            self.window = None

    def _install_style(self) -> None:
        css = b"""
        window { background: #111827; color: #f3f4f6; }
        entry, combobox, scrolledwindow { background: #1f2937; color: #f9fafb; }
        entry { padding: 12px; border-radius: 12px; }
        list { background: transparent; }
        row { border-radius: 10px; padding: 7px; }
        row:selected { background: #334b70; }
        button { padding: 8px 13px; border-radius: 9px; }
        .dim-label { color: #9ca3af; }
        """
        provider = Gtk.CssProvider()
        provider.load_from_data(css)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

    def _clear_filters(self, *_args) -> None:
        """Reset every visible filter and refresh the application list once."""
        self.search.handler_block_by_func(self._refresh)
        self.category.handler_block_by_func(self._refresh)
        self.favorites.handler_block_by_func(self._refresh)
        try:
            self.search.set_text("")
            self.category.set_active(0)
            self.favorites.set_active(False)
        finally:
            self.search.handler_unblock_by_func(self._refresh)
            self.category.handler_unblock_by_func(self._refresh)
            self.favorites.handler_unblock_by_func(self._refresh)
        self.controller.clear_filters()
        self._refresh()

    def _refresh(self, *_args) -> None:
        if self.controller is None or not hasattr(self, "listbox"):
            return
        category = self.category.get_active_text()
        category_value = self._category_values.get(category, category)
        if not category_value or category_value.casefold() not in {
            value.casefold() for value in self.controller.categories
        }:
            category_value = self.controller.state.category
        self.controller.set_filters(
            query=self.search.get_text(),
            category=category_value,
            favorites_only=self.favorites.get_active(),
        )

        for child in self.listbox.get_children():
            self.listbox.remove(child)
        self.rows = {}
        for entry in self.controller.entries:
            row = Gtk.ListBoxRow()
            row.desktop_id = entry.desktop_id
            row.get_accessible().set_name(f"{entry.name}, {entry.category}")
            row.set_tooltip_text(f"Open {entry.name}")
            line = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=13)
            line.set_border_width(7)
            image = self._make_icon(entry.icon)
            line.pack_start(image, False, False, 3)
            labels = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            name = Gtk.Label(label=entry.name)
            name.set_halign(Gtk.Align.START)
            name.set_xalign(_desktop_text_alignment())
            name.get_style_context().add_class("heading")
            detail = Gtk.Label(label=entry.category)
            detail.set_halign(Gtk.Align.START)
            detail.set_xalign(_desktop_text_alignment())
            detail.get_style_context().add_class("dim-label")
            labels.pack_start(name, False, False, 0)
            labels.pack_start(detail, False, False, 0)
            line.pack_start(labels, True, True, 0)
            if entry.favorite:
                star = Gtk.Label(label="★")
                star.get_style_context().add_class("dim-label")
                line.pack_end(star, False, False, 8)
            row.add(line)
            self.listbox.add(row)
            self.rows[entry.desktop_id] = row
        if not self.controller.entries:
            empty = Gtk.ListBoxRow()
            empty.set_selectable(False)
            empty.set_activatable(False)
            empty_label = Gtk.Label(label=_ui_text("empty"))
            empty_label.set_margin_top(32)
            empty_label.set_margin_bottom(32)
            empty_label.set_xalign(_desktop_text_alignment())
            empty_label.get_style_context().add_class("dim-label")
            empty.add(empty_label)
            self.listbox.add(empty)
        self.listbox.show_all()
        selected_id = self.controller.state.selected_desktop_id
        if selected_id in self.rows:
            self.listbox.select_row(self.rows[selected_id])
        else:
            first = self.listbox.get_row_at_index(0)
            if first:
                self.listbox.select_row(first)
        self._update_favorite_button()
        count = len(self.controller.entries)
        self.status.set_text(_ui_text("count_one") if count == 1 else _ui_text("count_many", count=count))

    def _on_row_selected(self, _listbox, row) -> None:
        desktop_id = getattr(row, "desktop_id", None) if row is not None else None
        if desktop_id is not None:
            try:
                self.controller.select_entry(desktop_id)
            except ValueError:
                # A stale/placeholder row must never become an actionable item.
                self.listbox.unselect_all()
        self._update_favorite_button()

    @staticmethod
    def _make_icon(icon_name):
        if icon_name and icon_name.startswith("/"):
            try:
                if os.path.isfile(icon_name):
                    image = Gtk.Image.new_from_file(icon_name)
                    image.set_pixel_size(30)
                    return image
            except OSError:
                pass
        image = Gtk.Image.new_from_icon_name(
            icon_name or "application-x-executable", Gtk.IconSize.DIALOG
        )
        image.set_pixel_size(30)
        return image

    def _selected_id(self):
        row = self.listbox.get_selected_row()
        return getattr(row, "desktop_id", None) if row else None

    def _update_favorite_button(self) -> None:
        selected_id = self._selected_id()
        entry = next((item for item in self.controller.entries
                      if item.desktop_id == selected_id), None)
        if entry and entry.favorite:
            self.favorite_button.set_label(_ui_text("favorite_remove"))
            self.favorite_button.get_accessible().set_name(_ui_text("favorite_remove"))
            self.favorite_button.set_sensitive(True)
        else:
            self.favorite_button.set_label(_ui_text("favorite_add"))
            self.favorite_button.get_accessible().set_name(_ui_text("favorite_add"))
            self.favorite_button.set_sensitive(entry is not None)

    def _toggle_favorite(self, *_args) -> None:
        selected_id = self._selected_id()
        if not selected_id:
            return
        self.controller.toggle_selected_favorite()
        self._refresh()

    def _launch_selected(self, *_args) -> None:
        selected_id = self._selected_id()
        if selected_id:
            self._launch_id(selected_id)

    def _launch_row(self, _listbox, row) -> None:
        desktop_id = getattr(row, "desktop_id", None) if row is not None else None
        if isinstance(desktop_id, str):
            self._launch_id(desktop_id)

    def _launch_id(self, desktop_id: str) -> None:
        # Only launch an item that is still present in the current filtered view.
        # This rejects placeholder rows and stale GTK callbacks after a refresh.
        if not isinstance(desktop_id, str):
            return
        entry = next((
            item for item in self.controller.entries
            if item.desktop_id == desktop_id
        ), None)
        if entry is None:
            return
        try:
            result = self.broker.dispatch(json.dumps({
                "version": 1,
                "action": "app.launch",
                "arguments": {"desktop_id": desktop_id},
            }))
            self.status.set_text(_ui_text("opening", name=entry.name))
            if result.get("ok"):
                self.quit()
        except (ActionError, OSError) as exc:
            self.status.set_text(_ui_text("open_error", error=exc))

    def _on_list_key_press(self, _listbox, event):
        if event.keyval not in (Gdk.KEY_Page_Up, Gdk.KEY_Page_Down):
            return False
        rows = [self.rows[entry.desktop_id]
                for entry in self.controller.entries
                if entry.desktop_id in self.rows]
        if not rows:
            return True
        current = self.listbox.get_selected_row()
        index = rows.index(current) if current in rows else 0
        row_height = rows[0].get_allocated_height()
        page_size = max(
            1, self.listbox.get_allocation().height // row_height
        ) if row_height > 0 else 5
        offset = -page_size if event.keyval == Gdk.KEY_Page_Up else page_size
        index = max(0, min(index + offset, len(rows) - 1))
        self.listbox.select_row(rows[index])
        rows[index].grab_focus()
        self._update_favorite_button()
        return True
    def _on_key_press(self, _widget, event):
        if event.keyval == Gdk.KEY_Escape:
            # First Escape clears an active search; a second closes the launcher.
            if self.search.get_text():
                self.search.set_text("")
                self.search.grab_focus()
            else:
                self.quit()
            return True
        if event.state & Gdk.ModifierType.CONTROL_MASK:
            if event.keyval in (Gdk.KEY_f, Gdk.KEY_F, Gdk.KEY_l, Gdk.KEY_L):
                self.search.grab_focus()
                self.search.select_region(0, -1)
                return True
            if event.keyval in (Gdk.KEY_d, Gdk.KEY_D):
                self._toggle_favorite()
                return True
        if event.keyval in (
            Gdk.KEY_Up, Gdk.KEY_Down, Gdk.KEY_Home, Gdk.KEY_End
        ):
            # Navigate only real catalog rows; the empty-state placeholder is
            # deliberately non-actionable and must never enter keyboard focus.
            rows = [self.rows[entry.desktop_id]
                    for entry in self.controller.entries
                    if entry.desktop_id in self.rows]
            if rows:
                current = self.listbox.get_selected_row()
                index = rows.index(current) if current in rows else 0
                if event.keyval == Gdk.KEY_Home:
                    index = 0
                elif event.keyval == Gdk.KEY_End:
                    index = len(rows) - 1
                else:
                    index += -1 if event.keyval == Gdk.KEY_Up else 1
                    index = max(0, min(index, len(rows) - 1))
                self.listbox.select_row(rows[index])
            else:
                self.listbox.unselect_all()
            self._update_favorite_button()
            return True
        if event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            self._launch_selected()
            return True
        return False

    def _show_startup_error(self, message: str) -> None:
        dialog = Gtk.MessageDialog(
            transient_for=None, flags=Gtk.DialogFlags.MODAL,
            message_type=Gtk.MessageType.ERROR, buttons=Gtk.ButtonsType.CLOSE,
            text=_ui_text("startup_error")
        )
        dialog.format_secondary_text(message)
        dialog.run()
        dialog.destroy()
        self.quit()


if __name__ == "__main__":
    raise SystemExit(NexusLauncher().run(sys.argv))
