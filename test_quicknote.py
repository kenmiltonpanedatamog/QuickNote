#!/usr/bin/env python3
import datetime as dt
import os
import socket
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import quicknote


class TestQuickNote(unittest.TestCase):
    def test_slugify(self):
        self.assertEqual(quicknote.slugify("Hello World!"), "hello-world")
        self.assertEqual(quicknote.slugify("  Buy 3x Milk & Eggs...  "), "buy-3x-milk-eggs")
        self.assertEqual(quicknote.slugify("안녕 세상 123"), "안녕-세상-123")
        self.assertEqual(quicknote.slugify("---"), "note")
        self.assertEqual(quicknote.slugify(""), "note")

    def test_save_note(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            notes_dir = Path(tmpdir)
            now = dt.datetime(2026, 12, 22, 14, 30, 15)

            path1 = quicknote.save_note(notes_dir, "Buy milk and bread", now=now)
            self.assertTrue(path1.is_file())
            self.assertEqual(path1.name, "2026-12-22_143015_buy-milk-and-bread.md")
            self.assertEqual(path1.read_text(encoding="utf-8"), "Buy milk and bread\n")

            path2 = quicknote.save_note(notes_dir, "Buy milk and bread", now=now)
            self.assertTrue(path2.is_file())
            self.assertEqual(path2.name, "2026-12-22_143015_buy-milk-and-bread-2.md")
            self.assertEqual(path2.read_text(encoding="utf-8"), "Buy milk and bread\n")

    def test_save_note_empty(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaises(ValueError):
                quicknote.save_note(Path(tmpdir), "   \n  ")

    def test_append_daily_note_new_and_multiple(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            notes_dir = Path(tmpdir) / "nested" / "notes"
            t1 = dt.datetime(2026, 12, 22, 9, 5, 10)
            t2 = dt.datetime(2026, 12, 22, 14, 30, 0)

            path1 = quicknote.append_daily_note(notes_dir, "Morning standup notes", now=t1)
            self.assertTrue(path1.is_file())
            self.assertEqual(path1.name, "2026-12-22.md")
            self.assertEqual(path1.read_text(encoding="utf-8"), "- 09:05 Morning standup notes\n")

            path2 = quicknote.append_daily_note(notes_dir, "Follow up on PR", now=t2)
            self.assertEqual(path1, path2)
            self.assertEqual(
                path2.read_text(encoding="utf-8"),
                "- 09:05 Morning standup notes\n- 14:30 Follow up on PR\n",
            )

    def test_append_daily_note_multiline_and_missing_trailing_newline(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            notes_dir = Path(tmpdir)
            now = dt.datetime(2026, 12, 22, 16, 45, 0)
            daily_file = notes_dir / "2026-12-22.md"
            daily_file.write_text("# Daily Log", encoding="utf-8")

            path = quicknote.append_daily_note(
                notes_dir,
                "   \nFirst line\nSecond line\nThird line",
                now=now,
            )
            self.assertEqual(path, daily_file)
            self.assertEqual(
                daily_file.read_text(encoding="utf-8"),
                "# Daily Log\n- 16:45 First line\n  Second line\n  Third line\n",
            )

    def test_append_daily_note_empty(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaises(ValueError):
                quicknote.append_daily_note(Path(tmpdir), "   \n\t ")

    def test_config_daily_note_default_and_persistence(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.ini"

            # Default when file does not exist is True
            default_cfg = quicknote.load_config(config_path)
            self.assertTrue(default_cfg.daily_note)

            # Persist False and reload
            cfg_false = quicknote.Config(
                notes_dir=Path(tmpdir) / "Notes",
                daily_note=False,
                source=config_path,
            )
            quicknote.save_config_file(cfg_false)
            self.assertIn("daily_note = false", config_path.read_text(encoding="utf-8"))
            self.assertFalse(quicknote.load_config(config_path).daily_note)

            # Persist True and reload
            cfg_true = quicknote.Config(
                notes_dir=Path(tmpdir) / "Notes",
                daily_note=True,
                source=config_path,
            )
            quicknote.save_config_file(cfg_true)
            self.assertIn("daily_note = true", config_path.read_text(encoding="utf-8"))
            self.assertTrue(quicknote.load_config(config_path).daily_note)

    def test_load_and_save_config(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.ini"
            cfg = quicknote.Config(
                notes_dir=Path(tmpdir) / "CustomNotes",
                width=620,
                opacity=0.7,
                close_on_blur=False,
                notify=False,
                source=config_path,
            )
            quicknote.save_config_file(cfg)
            self.assertTrue(config_path.is_file())

            loaded = quicknote.load_config(config_path)
            self.assertEqual(loaded.width, 620)
            self.assertEqual(loaded.opacity, 0.7)
            self.assertFalse(loaded.close_on_blur)
            self.assertFalse(loaded.notify)
            self.assertEqual(loaded.notes_dir, Path(tmpdir) / "CustomNotes")

    def test_fast_ini_parser_comments_and_colons(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.ini"
            config_path.write_text(
                "# Comment line\n"
                "; Another comment\n"
                "[general]\n"
                "notes_dir: ~/Obsidian/Inbox\n"
                "close_on_blur = no\n"
                "notify = off\n"
                "\n"
                "[appearance]\n"
                "width = 480\n"
                "opacity = 0.65\n",
                encoding="utf-8",
            )
            loaded = quicknote.load_config(config_path)
            self.assertEqual(loaded.width, 480)
            self.assertEqual(loaded.opacity, 0.65)
            self.assertFalse(loaded.close_on_blur)
            self.assertFalse(loaded.notify)
            self.assertTrue(str(loaded.notes_dir).endswith("Obsidian/Inbox"))

    def test_config_immutability(self):
        cfg = quicknote.Config(notes_dir=Path("/tmp"))
        with self.assertRaises(AttributeError):
            cfg.width = 600  # type: ignore[misc]

    def test_build_css_obsidian_theme(self):
        cfg = quicknote.Config(notes_dir=Path("/tmp"), width=500, opacity=0.8)
        css = quicknote.build_css(cfg)
        self.assertIn("window.qn-window", css)
        # Obsidian dark charcoal primary background
        self.assertIn("rgba(30, 30, 30, 0.800)", css)
        # Obsidian amethyst purple accent
        self.assertIn("#a882ff", css)
        self.assertIn("#7f6df2", css)
        self.assertIn("#1e1e1e", css)
        # Window chrome explicitly cleared
        window_block = css.split("window.qn-window {", 1)[1].split("}", 1)[0]
        self.assertIn("border: none;", window_block)
        self.assertIn("box-shadow: none;", window_block)
        self.assertIn("outline: none;", window_block)
        # Multi-line TextView & placeholder selectors
        self.assertIn("scrolledwindow.qn-scroll", css)
        self.assertIn("textview.qn-entry", css)
        self.assertIn("textview.qn-entry text", css)
        self.assertIn(".qn-placeholder", css)

    def test_build_css_all_theme_presets(self):
        expected_markers = {
            "obsidian": ("rgba(30, 30, 30, 0.850)", "#a882ff", "#1e1e1e"),
            "light": ("rgba(250, 250, 252, 0.850)", "#7c3aed", "#1e1e24"),
            "catppuccin": ("rgba(30, 30, 46, 0.850)", "#cba6f7", "#1e1e2e"),
            "adwaita": ("rgba(36, 36, 36, 0.850)", "#3584e4", "#242424"),
        }
        self.assertEqual(set(quicknote.THEMES.keys()), set(expected_markers.keys()))

        rendered: dict[str, str] = {}
        for name, markers in expected_markers.items():
            cfg = quicknote.Config(notes_dir=Path("/tmp"), opacity=0.85, theme=name)
            css = quicknote.build_css(cfg)
            self.assertIn("window.qn-window", css)
            self.assertIn(".qn-prefs-card dropdown > button", css)
            self.assertIn(".qn-prefs-card popover > contents", css)
            for marker in markers:
                self.assertIn(marker, css)
            rendered[name] = css

        self.assertEqual(len(set(rendered.values())), len(expected_markers))

    def test_theme_unknown_fallback_and_persistence(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.ini"

            # Unknown theme falls back to "obsidian"
            config_path.write_text(
                "[appearance]\ntheme = solarized-neon\n",
                encoding="utf-8",
            )
            loaded_unknown = quicknote.load_config(config_path)
            self.assertEqual(loaded_unknown.theme, "obsidian")
            self.assertEqual(
                quicknote.build_css(
                    quicknote.Config(notes_dir=Path("/tmp"), theme="nonexistent")
                ),
                quicknote.build_css(
                    quicknote.Config(notes_dir=Path("/tmp"), theme="obsidian")
                ),
            )

            # Uppercase / mixed-case theme normalizes to lowercase
            config_path.write_text(
                "[appearance]\ntheme = Catppuccin\n",
                encoding="utf-8",
            )
            loaded_upper = quicknote.load_config(config_path)
            self.assertEqual(loaded_upper.theme, "catppuccin")

            # Save and reload persists theme
            for theme_name in ("light", "catppuccin", "adwaita", "obsidian"):
                cfg = quicknote.Config(
                    notes_dir=Path(tmpdir) / "Notes",
                    width=540,
                    opacity=0.9,
                    theme=theme_name,
                    source=config_path,
                )
                quicknote.save_config_file(cfg)
                reloaded = quicknote.load_config(config_path)
                self.assertEqual(reloaded.theme, theme_name)

    def test_preferences_dialog_frameless_and_escape(self):
        quicknote._ensure_gtk_loaded()
        if quicknote.Gdk.Display.get_default() is None:
            self.skipTest("No GDK display available")

        PreferencesDialog, QuickNoteApplication = quicknote._create_ui_classes()
        app = QuickNoteApplication(quicknote.Config(notes_dir=Path("/tmp")), non_unique=True)
        prefs = PreferencesDialog(app)
        try:
            self.assertFalse(prefs.get_decorated())
            self.assertFalse(prefs.get_deletable())
            self.assertFalse(prefs.get_resizable())
            self.assertIn("qn-window", prefs.get_css_classes())

            controllers = prefs.observe_controllers()
            has_capture_key_ctrl = any(
                isinstance(controllers.get_item(i), quicknote.Gtk.EventControllerKey)
                and controllers.get_item(i).get_propagation_phase()
                == quicknote.Gtk.PropagationPhase.CAPTURE
                for i in range(controllers.get_n_items())
            )
            self.assertTrue(has_capture_key_ctrl)

            app._prefs_dialog = prefs
            self.assertTrue(app._prefs_open)
            self.assertTrue(prefs.switch_daily.get_active())
            handled = prefs._on_key_pressed(None, quicknote.Gdk.KEY_Escape, 0, 0)
            self.assertTrue(handled)
            self.assertFalse(app._prefs_open)
            self.assertIsNone(app._prefs_dialog)
        finally:
            prefs.destroy()

    def test_preferences_dialog_browse_folder_picker(self):
        quicknote._ensure_gtk_loaded()
        if quicknote.Gdk.Display.get_default() is None:
            self.skipTest("No GDK display available")

        PreferencesDialog, QuickNoteApplication = quicknote._create_ui_classes()
        with tempfile.TemporaryDirectory() as tmpdir:
            existing_dir = Path(tmpdir)
            app = QuickNoteApplication(
                quicknote.Config(notes_dir=existing_dir), non_unique=True
            )
            prefs = PreferencesDialog(app)
            try:
                self.assertIsInstance(prefs.btn_browse, quicknote.Gtk.Button)
                self.assertEqual(
                    prefs.btn_browse.get_icon_name(), "folder-open-symbolic"
                )
                dir_box = prefs.entry_dir.get_parent()
                self.assertIsInstance(dir_box, quicknote.Gtk.Box)
                self.assertEqual(
                    dir_box.get_orientation(), quicknote.Gtk.Orientation.HORIZONTAL
                )
                self.assertIs(prefs.btn_browse.get_parent(), dir_box)

                # 1. Existing folder sets initial folder and updates entry_dir on selection
                fake_dialog = mock.MagicMock()
                selected_home_dir = Path.home() / "Documents" / "PickedNotes"
                fake_dialog.select_folder_finish.return_value = (
                    quicknote.Gio.File.new_for_path(str(selected_home_dir))
                )

                with mock.patch.object(
                    quicknote.Gtk, "FileDialog", return_value=fake_dialog
                ):
                    prefs._on_browse_clicked(prefs.btn_browse)

                fake_dialog.set_title.assert_called_once_with("Choose Notes Folder")
                fake_dialog.set_initial_folder.assert_called_once()
                initial_gfile = fake_dialog.set_initial_folder.call_args.args[0]
                self.assertEqual(initial_gfile.get_path(), str(existing_dir))
                fake_dialog.select_folder.assert_called_once()
                parent_arg, cancellable_arg, callback = (
                    fake_dialog.select_folder.call_args.args
                )
                self.assertIs(parent_arg, prefs)
                self.assertIsNone(cancellable_arg)

                callback(fake_dialog, mock.MagicMock())
                self.assertEqual(
                    prefs.entry_dir.get_text(), "~/Documents/PickedNotes"
                )

                # 2. Folder outside home uses full path
                outside_dir = "/tmp/quicknote-outside-home"
                fake_dialog.select_folder_finish.return_value = (
                    quicknote.Gio.File.new_for_path(outside_dir)
                )
                callback(fake_dialog, mock.MagicMock())
                self.assertEqual(prefs.entry_dir.get_text(), outside_dir)

                # 3. GLib.Error (user cancel/dismiss) handled cleanly without altering entry
                fake_dialog.select_folder_finish.side_effect = quicknote.GLib.Error(
                    "Dismissed by user"
                )
                callback(fake_dialog, mock.MagicMock())
                self.assertEqual(prefs.entry_dir.get_text(), outside_dir)

                # 4. Non-existent directory does not call set_initial_folder
                missing_dir = existing_dir / "does-not-exist"
                prefs.entry_dir.set_text(str(missing_dir))
                fake_dialog2 = mock.MagicMock()
                with mock.patch.object(
                    quicknote.Gtk, "FileDialog", return_value=fake_dialog2
                ):
                    prefs._on_browse_clicked(prefs.btn_browse)
                fake_dialog2.set_initial_folder.assert_not_called()

                # 5. Wayland layer-shell keyboard mode & layer toggled NONE/BOTTOM -> EXCLUSIVE/OVERLAY
                fake_ls = mock.MagicMock()
                fake_ls.KeyboardMode.NONE = "NONE"
                fake_ls.KeyboardMode.EXCLUSIVE = "EXCLUSIVE"
                fake_ls.Layer.BOTTOM = "BOTTOM"
                fake_ls.Layer.OVERLAY = "OVERLAY"
                prefs._layer_shell_prefs = True
                fake_dialog3 = mock.MagicMock()
                fake_dialog3.select_folder_finish.side_effect = quicknote.GLib.Error(
                    "Cancelled"
                )
                with (
                    mock.patch.object(quicknote, "_LAYER_SHELL", fake_ls),
                    mock.patch.object(
                        quicknote.Gtk, "FileDialog", return_value=fake_dialog3
                    ),
                    mock.patch.object(prefs, "present") as mock_present,
                ):
                    prefs._on_browse_clicked(prefs.btn_browse)
                    fake_ls.set_keyboard_mode.assert_called_once_with(prefs, "NONE")
                    fake_ls.set_layer.assert_called_once_with(prefs, "BOTTOM")
                    cb3 = fake_dialog3.select_folder.call_args.args[2]
                    cb3(fake_dialog3, mock.MagicMock())
                    self.assertEqual(
                        fake_ls.set_keyboard_mode.call_args_list,
                        [mock.call(prefs, "NONE"), mock.call(prefs, "EXCLUSIVE")],
                    )
                    self.assertEqual(
                        fake_ls.set_layer.call_args_list,
                        [mock.call(prefs, "BOTTOM"), mock.call(prefs, "OVERLAY")],
                    )
                    mock_present.assert_called_once()
            finally:
                prefs.destroy()

    def test_daily_mode_ctrl_d_toggle_and_badge(self):
        quicknote._ensure_gtk_loaded()
        if quicknote.Gdk.Display.get_default() is None:
            self.skipTest("No GDK display available")

        _, QuickNoteApplication = quicknote._create_ui_classes()
        app = QuickNoteApplication(quicknote.Config(notes_dir=Path("/tmp")), non_unique=True)
        app.set_application_id("net.local.quicknote.test.daily")
        app.register(None)
        app._build_window(present=False)
        try:
            self.assertTrue(app._daily_mode)
            self.assertEqual(app.badge_btn.get_label(), "DAILY")
            self.assertIn("Ctrl+D to toggle", app.badge_btn.get_tooltip_text())

            handled = app._on_key_pressed(
                None,
                quicknote.Gdk.KEY_d,
                0,
                quicknote.Gdk.ModifierType.CONTROL_MASK,
            )
            self.assertTrue(handled)
            self.assertFalse(app._daily_mode)
            self.assertEqual(app.badge_btn.get_label(), "NEW FILE")
            self.assertIn("new .md file", app.badge_btn.get_tooltip_text())

            app.badge_btn.emit("clicked")
            self.assertTrue(app._daily_mode)
            self.assertEqual(app.badge_btn.get_label(), "DAILY")
        finally:
            if app.window is not None:
                app.window.destroy()

    def test_multiline_textview_placeholder_and_shift_enter(self):
        quicknote._ensure_gtk_loaded()
        if quicknote.Gdk.Display.get_default() is None:
            self.skipTest("No GDK display available")

        _, QuickNoteApplication = quicknote._create_ui_classes()
        with tempfile.TemporaryDirectory() as tmpdir:
            notes_dir = Path(tmpdir)
            cfg = quicknote.Config(notes_dir=notes_dir, notify=False, daily_note=False)
            app = QuickNoteApplication(cfg, non_unique=True)
            app.set_application_id("net.local.quicknote.test.multiline")
            app.register(None)
            app._build_window(present=False)
            try:
                # Widget types and auto-grow configuration
                self.assertIsInstance(app.entry, quicknote.Gtk.TextView)
                self.assertEqual(app.entry.get_wrap_mode(), quicknote.Gtk.WrapMode.WORD_CHAR)
                self.assertFalse(app.entry.get_accepts_tab())

                self.assertIsInstance(app.scrolled_window, quicknote.Gtk.ScrolledWindow)
                self.assertTrue(app.scrolled_window.get_propagate_natural_height())
                self.assertEqual(app.scrolled_window.get_max_content_height(), 168)
                h_policy, v_policy = app.scrolled_window.get_policy()
                self.assertEqual(h_policy, quicknote.Gtk.PolicyType.NEVER)
                self.assertEqual(v_policy, quicknote.Gtk.PolicyType.AUTOMATIC)

                # Placeholder visibility toggling
                self.assertIsNotNone(app.placeholder_label)
                self.assertEqual(app.placeholder_label.get_text(), "Write a note…")
                self.assertTrue(app.placeholder_label.get_visible())

                buf = app.entry.get_buffer()
                buf.set_text("Line 1")
                self.assertFalse(app.placeholder_label.get_visible())

                app._clear_entry_text()
                self.assertTrue(app.placeholder_label.get_visible())

                # Shift+Enter inserts a newline without saving
                buf.set_text("Line 1")
                buf.place_cursor(buf.get_end_iter())
                handled = app._on_entry_key_pressed(
                    None, quicknote.Gdk.KEY_Return, 0, quicknote.Gdk.ModifierType.SHIFT_MASK
                )
                self.assertTrue(handled)
                self.assertEqual(app._get_entry_text(), "Line 1\n")
                self.assertEqual(list(notes_dir.glob("*.md")), [])

                # Shift+KP_Enter also inserts a newline without saving
                buf.insert_at_cursor("Line 2")
                handled_kp = app._on_entry_key_pressed(
                    None, quicknote.Gdk.KEY_KP_Enter, 0, quicknote.Gdk.ModifierType.SHIFT_MASK
                )
                self.assertTrue(handled_kp)
                self.assertEqual(app._get_entry_text(), "Line 1\nLine 2\n")
                self.assertEqual(list(notes_dir.glob("*.md")), [])

                # Enter without Shift saves the multi-line note
                buf.insert_at_cursor("Line 3")
                handled_save = app._on_entry_key_pressed(None, quicknote.Gdk.KEY_Return, 0, 0)
                self.assertTrue(handled_save)

                saved_files = list(notes_dir.glob("*.md"))
                self.assertEqual(len(saved_files), 1)
                self.assertEqual(
                    saved_files[0].read_text(encoding="utf-8"),
                    "Line 1\nLine 2\nLine 3\n",
                )
            finally:
                if app.window is not None:
                    app.window.destroy()

    def test_daemon_socket_ipc(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            sock_path = os.path.join(tmpdir, "qn.sock")
            received: list[str] = []

            srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            srv.bind(sock_path)
            srv.listen(1)

            def serve_once():
                conn, _ = srv.accept()
                try:
                    received.append(conn.recv(256).decode("utf-8").strip())
                    conn.sendall(b"OK")
                finally:
                    conn.close()
                    srv.close()

            t = threading.Thread(target=serve_once, daemon=True)
            t.start()
            try:
                self.assertTrue(quicknote.try_wake_daemon("show", socket_path=sock_path))
                t.join(timeout=2.0)
                self.assertEqual(len(received), 1)
                self.assertTrue(received[0].startswith("show"))
            finally:
                if os.path.exists(sock_path):
                    os.unlink(sock_path)

    def test_daemon_socket_isolation_by_config(self):
        s1 = quicknote.daemon_socket_path("/tmp/a/config.ini")
        s2 = quicknote.daemon_socket_path("/tmp/b/config.ini")
        if s1 is not None and s2 is not None:
            self.assertNotEqual(s1, s2)

    def test_find_app_logo_path(self):
        logo_path = quicknote._find_app_logo_path()
        self.assertIsNotNone(logo_path)
        assert logo_path is not None
        self.assertTrue(logo_path.is_file())
        self.assertEqual(logo_path.name, "quicknote.svg")
        self.assertEqual(logo_path.parent.name, "assets")

    def test_create_app_logo_widget(self):
        quicknote._ensure_gtk_loaded()
        if quicknote.Gdk.Display.get_default() is None:
            self.skipTest("No GDK display available")

        widget = quicknote._create_app_logo_widget()
        self.assertIsInstance(widget, quicknote.Gtk.Image)
        self.assertEqual(widget.get_pixel_size(), 22)
        self.assertIn("qn-app-logo", widget.get_css_classes())
        self.assertNotIn("qn-app-icon", widget.get_css_classes())

    def test_save_note_custom_filename_patterns(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            notes_dir = Path(tmpdir)
            now = dt.datetime(2026, 12, 22, 14, 30, 15)

            p1 = quicknote.save_note(
                notes_dir, "Project Ideas", now=now, filename_pattern="{date}_{slug}.md"
            )
            self.assertEqual(p1.name, "2026-12-22_project-ideas.md")

            p2 = quicknote.save_note(
                notes_dir, "Project Ideas", now=now, filename_pattern="{slug}.md"
            )
            self.assertEqual(p2.name, "project-ideas.md")
            p2_dup = quicknote.save_note(
                notes_dir, "Project Ideas", now=now, filename_pattern="{slug}.md"
            )
            self.assertEqual(p2_dup.name, "project-ideas-2.md")

            p3 = quicknote.save_note(
                notes_dir, "Quick thought", now=now, filename_pattern="{timestamp}.md"
            )
            self.assertEqual(p3.name, "20261222143015.md")

            # Missing extension automatically gets .md; granular date/time tokens work
            p4 = quicknote.save_note(
                notes_dir,
                "Granular Test",
                now=now,
                filename_pattern="{year}{month}{day}-{hour}{minute}{second}_{slug}",
            )
            self.assertEqual(p4.name, "20261222-143015_granular-test.md")

            # Multi-line note uses first non-empty line for {slug}
            p5 = quicknote.save_note(
                notes_dir,
                "\nFirst Title\nSecond body line",
                now=now,
                filename_pattern="{slug}.md",
            )
            self.assertEqual(p5.name, "first-title.md")

    def test_save_note_filename_sanitization_and_fallback(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            notes_dir = Path(tmpdir)
            now = dt.datetime(2026, 12, 22, 14, 30, 15)

            # Path traversal attempts must stay inside notes_dir
            p_trav = quicknote.save_note(
                notes_dir, "Secret Note", now=now, filename_pattern="../../etc/{slug}.md"
            )
            self.assertEqual(p_trav.parent, notes_dir)
            self.assertNotIn("..", p_trav.name)
            self.assertNotIn("/", p_trav.name)
            self.assertNotIn("\\", p_trav.name)
            self.assertTrue(p_trav.name.endswith(".md"))

            p_win = quicknote.save_note(
                notes_dir, "Win Path", now=now, filename_pattern="sub\\dir\\{slug}"
            )
            self.assertEqual(p_win.parent, notes_dir)
            self.assertNotIn("\\", p_win.name)
            self.assertTrue(p_win.name.endswith(".md"))

            p_dots = quicknote.save_note(
                notes_dir, "Only Dots", now=now, filename_pattern="../../../"
            )
            self.assertEqual(p_dots.parent, notes_dir)
            self.assertEqual(p_dots.name, "2026-12-22_143015_only-dots.md")

            # Unknown or malformed placeholders fall back to default pattern safely
            p_unknown = quicknote.save_note(
                notes_dir, "Fallback Test", now=now, filename_pattern="{unknown}_{slug}.md"
            )
            self.assertEqual(p_unknown.name, "2026-12-22_143015_fallback-test.md")

            p_bad = quicknote.save_note(
                notes_dir, "Malformed Brace", now=now, filename_pattern="{date_{slug}.md"
            )
            self.assertEqual(p_bad.name, "2026-12-22_143015_malformed-brace.md")

            p_attr = quicknote.save_note(
                notes_dir, "Attr Typo", now=now, filename_pattern="{date.md}"
            )
            self.assertEqual(p_attr.name, "2026-12-22_143015_attr-typo.md")

            p_index = quicknote.save_note(
                notes_dir, "Index Typo", now=now, filename_pattern="{date[foo]}.md"
            )
            self.assertEqual(p_index.name, "2026-12-22_143015_index-typo.md")

    def test_save_note_custom_template(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            notes_dir = Path(tmpdir)
            now = dt.datetime(2026, 12, 22, 14, 30, 15)

            # Literal \n escape sequences (as stored in config.ini)
            tpl_escaped = r"---\ncreated: {datetime}\ndate: {date}\ntime: {time}\nts: {timestamp}\n---\n\n# {title}\n\n{content}"
            p1 = quicknote.save_note(
                notes_dir,
                "Meeting Notes\n- Discuss Q1 roadmap",
                now=now,
                note_template=tpl_escaped,
            )
            expected = (
                "---\n"
                "created: 2026-12-22T14:30:15\n"
                "date: 2026-12-22\n"
                "time: 14:30\n"
                "ts: 20261222143015\n"
                "---\n\n"
                "# Meeting Notes\n\n"
                "Meeting Notes\n- Discuss Q1 roadmap\n"
            )
            self.assertEqual(p1.read_text(encoding="utf-8"), expected)

            # {text} alias and content with literal braces
            p2 = quicknote.save_note(
                notes_dir,
                'JSON payload: {"ok": true}',
                now=now,
                note_template="[{date} {time}] {text}",
            )
            self.assertEqual(
                p2.read_text(encoding="utf-8"),
                '[2026-12-22 14:30] JSON payload: {"ok": true}\n',
            )

            # Invalid template placeholder safely falls back to raw note text
            p3 = quicknote.save_note(
                notes_dir,
                "Raw fallback",
                now=now,
                note_template="Header: {nonexistent}\n{content}",
            )
            self.assertEqual(p3.read_text(encoding="utf-8"), "Raw fallback\n")

            p4 = quicknote.save_note(
                notes_dir,
                "Bad index fallback",
                now=now,
                note_template="{content[foo]}",
            )
            self.assertEqual(p4.read_text(encoding="utf-8"), "Bad index fallback\n")

    def test_config_round_trip_filename_and_template(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.ini"
            template = "---\ncreated: {datetime}\n---\n\n{content}"
            cfg = quicknote.Config(
                notes_dir=Path(tmpdir) / "Notes",
                width=560,
                opacity=0.85,
                close_on_blur=True,
                notify=False,
                source=config_path,
                filename_pattern="{date}_{slug}.md",
                note_template=template,
            )
            quicknote.save_config_file(cfg)

            raw_ini = config_path.read_text(encoding="utf-8")
            self.assertIn(r"note_template = ---\ncreated: {datetime}\n---\n\n{content}", raw_ini)
            self.assertIn("filename_pattern = {date}_{slug}.md", raw_ini)

            loaded = quicknote.load_config(config_path)
            self.assertEqual(loaded.filename_pattern, "{date}_{slug}.md")
            self.assertEqual(loaded.note_template, template)
            self.assertEqual(loaded, cfg)

            # End-to-end save using loaded config
            now = dt.datetime(2026, 12, 22, 9, 5, 0)
            saved = quicknote.save_note(
                loaded.notes_dir,
                "Hello Config",
                now=now,
                filename_pattern=loaded.filename_pattern,
                note_template=loaded.note_template,
            )
            self.assertEqual(saved.name, "2026-12-22_hello-config.md")
            self.assertEqual(
                saved.read_text(encoding="utf-8"),
                "---\ncreated: 2026-12-22T09:05:00\n---\n\nHello Config\n",
            )


if __name__ == "__main__":
    unittest.main()
