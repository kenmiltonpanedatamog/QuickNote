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
        # Obsidian default dark primary background (--color-base-00: #1c1c1c)
        self.assertIn("rgba(28, 28, 28, 0.800)", css)
        # Obsidian default dark accent (--color-accent / --color-accent-1)
        self.assertIn("#a68af9", css)
        self.assertIn("#8a5cf5", css)
        self.assertIn("#1c1c1c", css)
        self.assertIn("rgba(40, 40, 40, 0.830)", css)
        self.assertIn("#dadada", css)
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
        # Settings card matches main card translucency and theme background
        prefs_block = css.split(".qn-prefs-card {", 1)[1].split("}", 1)[0]
        self.assertIn("rgba(28, 28, 28, 0.800)", prefs_block)
        self.assertIn("border-radius: 16px;", prefs_block)

    def test_build_css_all_theme_presets(self):
        expected_markers = {
            "obsidian": ("rgba(28, 28, 28, 0.850)", "#a68af9", "#1c1c1c"),
            "light": ("rgba(250, 250, 252, 0.850)", "#7c3aed", "#1e1e24"),
            "paper": ("rgba(246, 240, 226, 0.850)", "#a63a2b", "#f4ede0"),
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
                self.assertEqual(prefs.btn_browse.get_label(), "Browse")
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

    def test_config_typewriter_sound_default_and_persistence(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.ini"
            default_cfg = quicknote.load_config(config_path)
            self.assertFalse(default_cfg.typewriter_sound)

            cfg_on = quicknote.Config(
                notes_dir=Path(tmpdir) / "Notes",
                typewriter_sound=True,
                source=config_path,
            )
            quicknote.save_config_file(cfg_on)
            self.assertIn("typewriter_sound = true", config_path.read_text(encoding="utf-8"))
            self.assertTrue(quicknote.load_config(config_path).typewriter_sound)

            cfg_off = quicknote.Config(
                notes_dir=Path(tmpdir) / "Notes",
                typewriter_sound=False,
                source=config_path,
            )
            quicknote.save_config_file(cfg_off)
            self.assertIn("typewriter_sound = false", config_path.read_text(encoding="utf-8"))
            self.assertFalse(quicknote.load_config(config_path).typewriter_sound)
            self.assertNotEqual(cfg_on, cfg_off)

    def test_detect_attachment_target_obsidian_and_fallback(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir).resolve()

            # Non-Obsidian folder -> <notes_dir>/attachments, standard Markdown links
            plain = root / "plain_notes"
            plain.mkdir()
            attach, use_wiki = quicknote._detect_attachment_target(plain)
            self.assertEqual(attach, plain / "attachments")
            self.assertFalse(use_wiki)

            # Obsidian vault with attachmentFolderPath="attachments"
            vault = root / "Vault"
            inbox = vault / "Inbox"
            obsidian = vault / ".obsidian"
            inbox.mkdir(parents=True)
            obsidian.mkdir(parents=True)
            (obsidian / "app.json").write_text(
                '{"attachmentFolderPath": "attachments"}', encoding="utf-8"
            )
            attach, use_wiki = quicknote._detect_attachment_target(inbox)
            self.assertEqual(attach, vault / "attachments")
            self.assertTrue(use_wiki)

            # Same-folder ("./") and useMarkdownLinks=true
            (obsidian / "app.json").write_text(
                '{"attachmentFolderPath": "./", "useMarkdownLinks": true}',
                encoding="utf-8",
            )
            attach, use_wiki = quicknote._detect_attachment_target(inbox)
            self.assertEqual(attach, inbox)
            self.assertFalse(use_wiki)

            # Empty attachmentFolderPath -> vault root
            (obsidian / "app.json").write_text("{}", encoding="utf-8")
            attach, use_wiki = quicknote._detect_attachment_target(inbox)
            self.assertEqual(attach, vault)
            self.assertTrue(use_wiki)

    def test_image_filename_collision_and_link_formatting(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir).resolve()
            notes_dir = root / "Inbox"
            attach_dir = root / "attachments"
            notes_dir.mkdir()
            attach_dir.mkdir()
            now = dt.datetime(2026, 12, 26, 12, 5, 9)

            f1 = quicknote._generate_image_filename(attach_dir, ".png", now=now)
            self.assertEqual(f1, "Pasted image 20261226120509.png")
            (attach_dir / f1).write_bytes(b"existing")

            f2 = quicknote._generate_image_filename(attach_dir, ".png", now=now)
            self.assertEqual(f2, "Pasted image 20261226120509 1.png")

            f3 = quicknote._generate_image_filename(attach_dir, ".png", now=now, reserved={f2})
            self.assertEqual(f3, "Pasted image 20261226120509 2.png")

            self.assertEqual(
                quicknote._format_image_link(f1, notes_dir, attach_dir, True),
                "![[Pasted image 20261226120509.png]]",
            )
            self.assertEqual(
                quicknote._format_image_link(f1, notes_dir, attach_dir, False),
                "![Pasted image 20261226120509.png](../attachments/Pasted%20image%2020261226120509.png)",
            )

    def test_write_pending_images_only_referenced(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            vault = Path(tmpdir).resolve()
            inbox = vault / "Inbox"
            (vault / ".obsidian").mkdir()
            (vault / ".obsidian" / "app.json").write_text(
                '{"attachmentFolderPath": "attachments"}', encoding="utf-8"
            )
            inbox.mkdir()

            pending = {
                "Pasted image 20261226120509.png": b"\x89PNG-keep",
                "Pasted image 20261226120510.png": b"\x89PNG-dropped",
            }
            written = quicknote._write_pending_images(
                inbox, "See ![[Pasted image 20261226120509.png]]", pending
            )
            self.assertEqual(len(written), 1)
            self.assertEqual(written[0], vault / "attachments" / "Pasted image 20261226120509.png")
            self.assertEqual(written[0].read_bytes(), b"\x89PNG-keep")
            self.assertFalse((vault / "attachments" / "Pasted image 20261226120510.png").exists())

            # Standard Markdown percent-encoded reference also resolves
            pending_enc = {"Pasted image 20261226120511.png": b"\x89PNG-enc"}
            written_enc = quicknote._write_pending_images(
                inbox,
                "![img](../attachments/Pasted%20image%2020261226120511.png)",
                pending_enc,
            )
            self.assertEqual(len(written_enc), 1)
            self.assertEqual(written_enc[0].read_bytes(), b"\x89PNG-enc")

    def test_paste_image_source_mode_and_save(self):
        quicknote._ensure_gtk_loaded()
        if quicknote.Gdk.Display.get_default() is None:
            self.skipTest("No GDK display available")

        _, QuickNoteApplication = quicknote._create_ui_classes()
        with tempfile.TemporaryDirectory() as tmpdir:
            vault = Path(tmpdir).resolve()
            inbox = vault / "Inbox"
            (vault / ".obsidian").mkdir()
            (vault / ".obsidian" / "app.json").write_text(
                '{"attachmentFolderPath": "attachments"}', encoding="utf-8"
            )
            inbox.mkdir()

            cfg = quicknote.Config(notes_dir=inbox, notify=False, daily_note=True)
            app = QuickNoteApplication(cfg, non_unique=True)
            app.set_application_id("net.local.quicknote.test.imagepaste")
            app.register(None)
            app._build_window(present=False)
            try:
                fake_png = b"\x89PNG\r\n\x1a\nfake-image-bytes"
                app._insert_pasted_image(fake_png, ".png")
                text = app._get_entry_text()
                self.assertTrue(text.startswith("![[Pasted image "))
                self.assertTrue(text.endswith(".png]]"))
                self.assertEqual(len(app._pending_images), 1)

                # Source mode only: no child paintable / Picture preview added to TextView
                self.assertIsNone(app.entry.get_first_child())
                # Image is NOT written to disk yet before Enter
                self.assertFalse((vault / "attachments").exists())

                # Pressing Enter saves both the image file and the note text
                app._on_entry_activate(app.entry)
                saved_images = list((vault / "attachments").glob("Pasted image *.png"))
                self.assertEqual(len(saved_images), 1)
                self.assertEqual(saved_images[0].read_bytes(), fake_png)

                saved_notes = list(inbox.glob("*.md"))
                self.assertEqual(len(saved_notes), 1)
                self.assertIn(text, saved_notes[0].read_text(encoding="utf-8"))

                # Clearing (e.g. Esc cancel) drops staged images without writing orphans
                app._insert_pasted_image(b"\x89PNG-orphan", ".png")
                self.assertEqual(len(app._pending_images), 1)
                app._clear_entry_text()
                self.assertEqual(len(app._pending_images), 0)
                self.assertEqual(len(list((vault / "attachments").glob("Pasted image *.png"))), 1)
            finally:
                if app.window is not None:
                    app.window.destroy()

    def test_typewriter_sound_assets_and_engine(self):
        sounds_dir = quicknote._find_sounds_dir()
        self.assertIsNotNone(sounds_dir)
        assert sounds_dir is not None

        engine = quicknote.TypewriterSoundEngine(sounds_dir)
        self.assertTrue(engine._ensure_loaded())
        self.assertEqual(engine._sample_rate, 48000)
        self.assertGreaterEqual(len(engine._samples.get("key", [])), 4)
        for kind in ("space", "backspace", "newline", "enter"):
            self.assertIn(kind, engine._samples)

        # Consecutive key strikes avoid repeating the exact same variation
        prev = None
        for _ in range(25):
            sample_path, _ = engine._pick_sample("key")
            if prev is not None:
                self.assertNotEqual(sample_path, prev)
            prev = sample_path

    def test_typewriter_sound_key_triggers_and_prefs_switch(self):
        quicknote._ensure_gtk_loaded()
        if quicknote.Gdk.Display.get_default() is None:
            self.skipTest("No GDK display available")

        PreferencesDialog, QuickNoteApplication = quicknote._create_ui_classes()
        with tempfile.TemporaryDirectory() as tmpdir:
            notes_dir = Path(tmpdir) / "Notes"
            notes_dir.mkdir()
            cfg = quicknote.Config(
                notes_dir=notes_dir,
                notify=False,
                daily_note=False,
                typewriter_sound=True,
                source=Path(tmpdir) / "config.ini",
            )
            app = QuickNoteApplication(cfg, non_unique=True)
            app.set_application_id("net.local.quicknote.test.sound")
            app.register(None)
            app._build_window(present=False)
            prefs = PreferencesDialog(app)
            try:
                self.assertTrue(prefs.switch_typewriter_sound.get_active())

                played: list[str] = []
                with mock.patch.object(app, "_play_sound", side_effect=played.append):
                    # Regular printable key
                    app._on_entry_key_pressed(None, quicknote.Gdk.KEY_a, 0, 0)
                    # Spacebar
                    app._on_entry_key_pressed(None, quicknote.Gdk.KEY_space, 0, 0)
                    # Backspace
                    app._on_entry_key_pressed(None, quicknote.Gdk.KEY_BackSpace, 0, 0)
                    # Shift+Enter -> newline next-page sound
                    app._on_entry_key_pressed(
                        None,
                        quicknote.Gdk.KEY_Return,
                        0,
                        quicknote.Gdk.ModifierType.SHIFT_MASK,
                    )
                    # Ctrl+V and modifier-only Shift stay silent
                    app._on_entry_key_pressed(
                        None,
                        quicknote.Gdk.KEY_v,
                        0,
                        quicknote.Gdk.ModifierType.CONTROL_MASK,
                    )
                    app._on_entry_key_pressed(None, quicknote.Gdk.KEY_Shift_L, 0, 0)
                    # Empty Enter does not ring the save bell
                    app._clear_entry_text()
                    app._on_entry_key_pressed(None, quicknote.Gdk.KEY_Return, 0, 0)
                    # Non-empty Enter rings the analog return bell
                    app.entry.get_buffer().set_text("hello")
                    app._on_entry_key_pressed(None, quicknote.Gdk.KEY_Return, 0, 0)

                self.assertEqual(
                    played,
                    ["key", "space", "backspace", "newline", "enter"],
                )
            finally:
                prefs.destroy()
                if app.window is not None:
                    app.window.destroy()

    def test_config_sound_pack_volume_limiter_bell_and_font(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.ini"
            default_cfg = quicknote.load_config(config_path)
            self.assertEqual(default_cfg.sound_pack, "1960s-mechanical")
            self.assertAlmostEqual(default_cfg.sound_volume, 0.80)
            self.assertTrue(default_cfg.sound_limiter)
            self.assertTrue(default_cfg.line_bell)
            self.assertFalse(default_cfg.typewriter_font)

            cfg = quicknote.Config(
                notes_dir=Path(tmpdir) / "Notes",
                theme="paper",
                typewriter_sound=True,
                sound_pack="olivetti-lettera-22",
                sound_volume=0.45,
                sound_limiter=False,
                line_bell=False,
                typewriter_font=True,
                source=config_path,
            )
            quicknote.save_config_file(cfg)
            loaded = quicknote.load_config(config_path)
            self.assertEqual(loaded, cfg)
            self.assertEqual(loaded.theme, "paper")
            self.assertEqual(loaded.sound_pack, "olivetti-lettera-22")
            self.assertAlmostEqual(loaded.sound_volume, 0.45)
            self.assertFalse(loaded.sound_limiter)
            self.assertFalse(loaded.line_bell)
            self.assertTrue(loaded.typewriter_font)

            # Unknown pack and out-of-range volume fall back/clamp safely
            config_path.write_text(
                "[general]\nsound_pack = unknown-pack\nsound_volume = 2.5\n",
                encoding="utf-8",
            )
            clamped = quicknote.load_config(config_path)
            self.assertEqual(clamped.sound_pack, "1960s-mechanical")
            self.assertAlmostEqual(clamped.sound_volume, 1.0)

    def test_all_four_sound_packs_load_and_switch(self):
        expected_packs = (
            "1960s-mechanical",
            "olivetti-lettera-22",
            "ibm-selectric-ii",
            "daisy-wheel",
        )
        self.assertEqual(set(quicknote.SOUND_PACKS.keys()), set(expected_packs))
        engine = quicknote.TypewriterSoundEngine(pack=expected_packs[0])
        for pack in expected_packs:
            engine.configure(pack=pack, volume=0.75, limiter=True)
            self.assertTrue(engine._ensure_loaded(), f"pack failed to load: {pack}")
            self.assertEqual(engine._sample_rate, 48000, f"unexpected rate for {pack}")
            self.assertGreaterEqual(len(engine._samples.get("key", [])), 6, f"too few keys in {pack}")
            for kind in ("space", "backspace", "newline", "enter", "bell"):
                self.assertIn(kind, engine._samples, f"missing {kind} in {pack}")

    def test_build_css_typewriter_font_toggle(self):
        css_normal = quicknote.build_css(quicknote.Config(notes_dir=Path("/tmp"), typewriter_font=False))
        css_mono = quicknote.build_css(quicknote.Config(notes_dir=Path("/tmp"), typewriter_font=True))
        self.assertNotIn("Courier Prime", css_normal)
        self.assertIn("Courier Prime", css_mono)
        self.assertIn("IBM Plex Mono", css_mono)
        self.assertIn(".qn-prefs-card scale > trough", css_mono)
        self.assertIn(".qn-prefs-card switch > slider", css_mono)
        self.assertIn(".qn-prefs-card spinbutton > button.down", css_mono)

    def test_top_path_footer_hints_ctrl_s_and_line_bell(self):
        quicknote._ensure_gtk_loaded()
        if quicknote.Gdk.Display.get_default() is None:
            self.skipTest("No GDK display available")

        PreferencesDialog, QuickNoteApplication = quicknote._create_ui_classes()
        with tempfile.TemporaryDirectory() as tmpdir:
            notes_dir = Path(tmpdir) / "Notes"
            notes_dir.mkdir()
            cfg = quicknote.Config(
                notes_dir=notes_dir,
                notify=False,
                daily_note=False,
                typewriter_sound=True,
                sound_pack="ibm-selectric-ii",
                sound_volume=0.6,
                sound_limiter=True,
                line_bell=True,
                typewriter_font=True,
                theme="paper",
                source=Path(tmpdir) / "config.ini",
            )
            app = QuickNoteApplication(cfg, non_unique=True)
            app.set_application_id("net.local.quicknote.test.analog")
            app.register(None)
            app._build_window(present=False)
            prefs = PreferencesDialog(app)
            try:
                # Path row is in the top half (before field), footer holds only shortcut labels
                children = []
                child = app.card.get_first_child()
                while child is not None:
                    children.append(child)
                    child = child.get_next_sibling()
                path_row = app.path_label.get_parent()
                self.assertLess(children.index(path_row), children.index(app.field))

                def collect_labels(widget):
                    found = []
                    if isinstance(widget, quicknote.Gtk.Label):
                        found.append(widget.get_text())
                    c = widget.get_first_child()
                    while c is not None:
                        found.extend(collect_labels(c))
                        c = c.get_next_sibling()
                    return found

                footer_labels = collect_labels(children[-1])
                for key in ("Enter", "Shift+Enter", "/", "Ctrl+D", "Ctrl+S", "Esc"):
                    self.assertIn(key, footer_labels)
                self.assertIn("cmds", footer_labels)
                self.assertNotIn(quicknote._display_path(notes_dir), footer_labels)

                # Ctrl+S is a no-op placeholder (consumes event, saves nothing)
                app.entry.get_buffer().set_text("Draft text")
                handled = app._on_key_pressed(
                    None,
                    quicknote.Gdk.KEY_s,
                    0,
                    quicknote.Gdk.ModifierType.CONTROL_MASK,
                )
                self.assertTrue(handled)
                self.assertEqual(list(notes_dir.glob("*.md")), [])
                self.assertEqual(app._get_entry_text(), "Draft text")

                # Line bell rings once when crossing 65 chars on the same line
                played: list[str] = []
                with mock.patch.object(app, "_play_sound", side_effect=played.append):
                    app._clear_entry_text()
                    buf = app.entry.get_buffer()
                    buf.insert_at_cursor("a" * 64)
                    self.assertEqual(played, [])
                    buf.insert_at_cursor("b")  # reaches 65 chars -> bell!
                    self.assertEqual(played, ["bell"])
                    buf.insert_at_cursor("c")  # 66 chars -> no second bell!
                    self.assertEqual(played, ["bell"])

                # Preferences controls reflect saved config
                self.assertEqual(prefs._selected_sound_pack(), "ibm-selectric-ii")
                self.assertAlmostEqual(prefs.scale_sound_volume.get_value(), 60.0)
                self.assertTrue(prefs.switch_sound_limiter.get_active())
                self.assertTrue(prefs.switch_line_bell.get_active())
                self.assertTrue(prefs.switch_typewriter_font.get_active())
                self.assertTrue(prefs.switch_show_stats.get_active())
                self.assertFalse(hasattr(prefs, "btn_test_sound"))

                # Reset filename pattern button restores default
                prefs.entry_filename_pattern.set_text("{slug}.md")
                prefs.btn_reset_pattern.emit("clicked")
                self.assertEqual(
                    prefs.entry_filename_pattern.get_text(),
                    quicknote.DEFAULT_FILENAME_PATTERN,
                )

                # Save & Apply updates config live WITHOUT closing Preferences
                app._prefs_dialog = prefs
                prefs.switch_show_stats.set_active(False)
                prefs._on_save_clicked(prefs.btn_save)
                self.assertTrue(app._prefs_open)
                self.assertFalse(prefs._cleaned_up)
                self.assertEqual(prefs.btn_save.get_label(), "Saved ✓")
                self.assertFalse(app.config.show_stats)
                self.assertFalse(app.stats_label.get_visible())

                # Re-enable stats and verify live current line + word/line counting
                prefs.switch_show_stats.set_active(True)
                prefs._on_save_clicked(prefs.btn_save)
                self.assertTrue(app.stats_label.get_visible())
                app._clear_entry_text()
                self.assertEqual(app.stats_label.get_text(), "Ln 1 · 0 words · 0 lines")
                app.entry.get_buffer().set_text("hello")
                self.assertEqual(app.stats_label.get_text(), "Ln 1 · 1 word · 1 line")
                buf = app.entry.get_buffer()
                buf.set_text("hello world\nagain")
                buf.place_cursor(buf.get_end_iter())
                self.assertEqual(app.stats_label.get_text(), "Ln 2 · 3 words · 2 lines")
                buf.place_cursor(buf.get_start_iter())
                self.assertEqual(app.stats_label.get_text(), "Ln 1 · 3 words · 2 lines")

                # Editable welcome text updates placeholder live and resets cleanly
                prefs.entry_placeholder.set_text("Capture a spark…")
                prefs._on_save_clicked(prefs.btn_save)
                self.assertEqual(app.config.placeholder_text, "Capture a spark…")
                self.assertEqual(app.placeholder_label.get_text(), "Capture a spark…")
                prefs.btn_reset_placeholder.emit("clicked")
                self.assertEqual(
                    prefs.entry_placeholder.get_text(),
                    quicknote.DEFAULT_PLACEHOLDER_TEXT,
                )

                # Undo button for note template clears template back to default empty
                prefs.entry_note_template.set_text("---\n---\n{content}")
                prefs.btn_reset_template.emit("clicked")
                self.assertEqual(prefs.entry_note_template.get_text(), "")
                self.assertEqual(prefs.btn_reset_pattern.get_label(), "Undo")
                self.assertEqual(prefs.btn_reset_template.get_label(), "Undo")
                self.assertEqual(prefs.btn_reset_placeholder.get_label(), "Undo")

                # Unified Settings view (no sidebar/navbar, version in header)
                self.assertFalse(hasattr(prefs, "settings_stack"))
                self.assertFalse(hasattr(prefs, "_nav_rows"))
                self.assertEqual(prefs.lbl_section_title.get_text(), "Settings")
                self.assertEqual(prefs.lbl_version.get_text(), f"QuickNote v{quicknote.VERSION}")
            finally:
                prefs.destroy()
                if app.window is not None:
                    app.window.destroy()

    def test_config_bom_nan_and_template_escape_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.ini"
            config_path.write_bytes(
                "\ufeff[general]\n"
                "notes_dir = ~/BomNotes\n"
                "daily_note = false\n"
                "sound_volume = nan\n"
                "[appearance]\n"
                "width = 610\n"
                "opacity = nan\n".encode("utf-8")
            )
            loaded = quicknote.load_config(config_path)
            self.assertFalse(loaded.daily_note)
            self.assertTrue(str(loaded.notes_dir).endswith("BomNotes"))
            self.assertEqual(loaded.width, 610)
            self.assertAlmostEqual(loaded.opacity, quicknote.DEFAULT_OPACITY)
            self.assertAlmostEqual(loaded.sound_volume, quicknote.DEFAULT_SOUND_VOLUME)

            # Saving preserves existing sections even when input file had a UTF-8 BOM
            quicknote.save_config_file(
                quicknote.Config(
                    notes_dir=loaded.notes_dir,
                    note_template=r"literal \n seq",
                    source=config_path,
                )
            )
            reloaded = quicknote.load_config(config_path)
            self.assertEqual(reloaded.note_template, r"literal \n seq")

    def test_save_note_truncates_overlong_filename(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            notes_dir = Path(tmpdir)
            saved = quicknote.save_note(notes_dir, "long name", filename_pattern="a" * 300 + ".md")
            self.assertTrue(saved.is_file())
            self.assertLessEqual(len(saved.name.encode("utf-8")), 210)
            self.assertTrue(saved.name.endswith(".md"))

    def test_audio_engine_idle_sleep_and_pack_reopen(self):
        import time

        engine = quicknote.TypewriterSoundEngine()
        open_calls = []
        close_calls = []

        def fake_open():
            open_calls.append(1)
            engine._pa_handle = object()
            return True

        def fake_close():
            close_calls.append(1)
            engine._pa_handle = None

        with (
            mock.patch.object(engine, "_init_pulse", return_value=True),
            mock.patch.object(engine, "_open_stream", side_effect=fake_open),
            mock.patch.object(engine, "_close_stream", side_effect=fake_close),
        ):
            engine._pulse = mock.MagicMock()
            engine._ctypes = mock.MagicMock()
            engine.IDLE_CLOSE_SECONDS = 0.05
            engine._ensure_thread()
            time.sleep(0.7)
            self.assertEqual(open_calls, [])

            # Switching sound packs schedules reopen instead of freeing from UI thread
            engine._pa_handle = object()
            engine.configure(pack="daisy-wheel")
            self.assertTrue(engine._reopen_stream)
            self.assertIsNotNone(engine._pa_handle)

            engine._stop = True
            engine._wake.set()
            engine._thread.join(timeout=1.0)

        # Muted subprocess fallback should not spawn an external player
        muted = quicknote.TypewriterSoundEngine(pack="1960s-mechanical", volume=0.0)
        muted._pulse_unavailable = True
        with mock.patch("subprocess.Popen") as m_popen:
            muted.play("key")
            m_popen.assert_not_called()

    def test_ime_escape_clipboard_guards_and_prefs_blank_dir(self):
        quicknote._ensure_gtk_loaded()
        if quicknote.Gdk.Display.get_default() is None:
            self.skipTest("No GDK display available")

        PreferencesDialog, QuickNoteApplication = quicknote._create_ui_classes()
        with tempfile.TemporaryDirectory() as tmpdir:
            notes_dir = Path(tmpdir) / "Notes"
            notes_dir.mkdir()
            config_path = Path(tmpdir) / "config.ini"
            cfg = quicknote.Config(
                notes_dir=notes_dir,
                notify=False,
                typewriter_sound=True,
                line_bell=True,
                source=config_path,
            )
            app = QuickNoteApplication(cfg, non_unique=True)
            app.set_application_id("net.local.quicknote.test.regressions")
            app.register(None)
            app._build_window(present=False)
            prefs = PreferencesDialog(app)
            try:
                # Escape during IME preedit must not dismiss the note window
                app._im_preedit_active = True
                with mock.patch.object(app, "_cancel") as m_cancel:
                    handled = app._on_key_pressed(None, quicknote.Gdk.KEY_Escape, 0, 0)
                    self.assertFalse(handled)
                    m_cancel.assert_not_called()
                app._im_preedit_active = False

                # Partial stream read failure must not insert corrupted image bytes
                app.window.set_visible(True)
                fake_stream = mock.MagicMock()
                fake_gbytes = mock.MagicMock()
                fake_gbytes.get_data.return_value = b"\x89PNG-partial"
                fake_stream.read_bytes.side_effect = [fake_gbytes, RuntimeError("broken pipe")]
                fake_cb = mock.MagicMock()
                fake_cb.read_finish.return_value = (fake_stream, "image/png")
                with mock.patch.object(app, "_insert_pasted_image") as m_ins:
                    app._on_clipboard_image_stream_ready(
                        fake_cb, mock.MagicMock(), (fake_cb, ".png")
                    )
                    m_ins.assert_not_called()
                    fake_cb.read_texture_async.assert_called_once()

                # Async clipboard paste must not insert into a hidden daemon window
                app._clear_entry_text()
                app.window.set_visible(False)
                fake_cb2 = mock.MagicMock()
                fake_cb2.read_text_finish.return_value = "ghost text"
                app._on_clipboard_text_fallback_ready(fake_cb2, mock.MagicMock())
                self.assertEqual(app._get_entry_text(), "")

                # Line bell rings when returning from another line to a 64-char line
                played: list[str] = []
                with mock.patch.object(app, "_play_sound", side_effect=played.append):
                    buf = app.entry.get_buffer()
                    buf.set_text("a" * 64 + "\nsecond")
                    buf.place_cursor(buf.get_end_iter())
                    ok, it = buf.get_iter_at_line_offset(0, 64)
                    self.assertTrue(ok)
                    buf.place_cursor(it)
                    buf.insert_at_cursor("b")
                    self.assertEqual(played, ["bell"])

                # Blank notes folder in Preferences persists default path instead of spaces
                prefs.entry_dir.set_text("   ")
                prefs._on_save_clicked(prefs.btn_save)
                raw_ini = config_path.read_text(encoding="utf-8")
                self.assertNotIn("notes_dir =    ", raw_ini)
                self.assertIn("~/Documents/QuickNotes", raw_ini)
                self.assertEqual(prefs.entry_dir.get_text(), "~/Documents/QuickNotes")
            finally:
                prefs.destroy()
                if app.window is not None:
                    app.window.destroy()

    def test_slash_command_parsing_filtering_and_rendering(self):
        # Trigger rules: start of text, after whitespace/newline, never in paths/URLs
        self.assertEqual(quicknote.extract_slash_query("/"), (0, ""))
        self.assertEqual(quicknote.extract_slash_query("/to"), (0, "to"))
        self.assertEqual(quicknote.extract_slash_query("Hello /H2"), (6, "h2"))
        self.assertEqual(quicknote.extract_slash_query("Line 1\n/code"), (7, "code"))
        self.assertIsNone(quicknote.extract_slash_query("https://example.com"))
        self.assertIsNone(quicknote.extract_slash_query("/home/user"))
        self.assertIsNone(quicknote.extract_slash_query("foo/bar"))
        self.assertIsNone(quicknote.extract_slash_query("/ "))
        self.assertIsNone(quicknote.extract_slash_query("plain text"))

        # Filtering prioritizes command prefix, then alias prefix, then substring
        self.assertEqual(len(quicknote.filter_slash_commands("")), len(quicknote.SLASH_COMMANDS))
        self.assertEqual(quicknote.filter_slash_commands("h2")[0]["id"], "h2")
        self.assertEqual(quicknote.filter_slash_commands("task")[0]["id"], "todo")
        self.assertEqual(quicknote.filter_slash_commands("today")[0]["id"], "date")
        self.assertEqual(quicknote.filter_slash_commands("nonexistentcmd"), [])

        # Rendering & cursor placement
        now = dt.datetime(2026, 12, 27, 11, 58, 0)
        self.assertEqual(quicknote.render_slash_insertion("todo", now=now), ("- [ ] ", 6))
        self.assertEqual(quicknote.render_slash_insertion("h1", now=now), ("# ", 2))
        self.assertEqual(quicknote.render_slash_insertion("code", now=now), ("```\n\n```", 4))
        self.assertEqual(quicknote.render_slash_insertion("inline", now=now), ("``", 1))
        self.assertEqual(quicknote.render_slash_insertion("link", now=now), ("[]()", 1))
        self.assertEqual(
            quicknote.render_slash_insertion("table", now=now),
            ("|  |  |\n| --- | --- |\n|  |  |", 2),
        )
        self.assertEqual(quicknote.render_slash_insertion("divider", now=now, at_line_start=True), ("---\n", 4))
        self.assertEqual(quicknote.render_slash_insertion("divider", now=now, at_line_start=False), ("\n---\n", 5))
        self.assertEqual(quicknote.render_slash_insertion("date", now=now), ("2026-12-27", 10))
        self.assertEqual(quicknote.render_slash_insertion("time", now=now), ("11:58", 5))
        self.assertEqual(quicknote.render_slash_insertion("datetime", now=now), ("2026-12-27 11:58", 16))
        with self.assertRaises(ValueError):
            quicknote.render_slash_insertion("does-not-exist")

    def test_slash_command_palette_ui_and_keyboard(self):
        quicknote._ensure_gtk_loaded()
        if quicknote.Gdk.Display.get_default() is None:
            self.skipTest("No GDK display available")

        _, QuickNoteApplication = quicknote._create_ui_classes()
        with tempfile.TemporaryDirectory() as tmpdir:
            notes_dir = Path(tmpdir)
            cfg = quicknote.Config(notes_dir=notes_dir, notify=False, daily_note=False)
            app = QuickNoteApplication(cfg, non_unique=True)
            app.set_application_id("net.local.quicknote.test.slash")
            app.register(None)
            app._build_window(present=False)
            try:
                buf = app.entry.get_buffer()
                self.assertFalse(app.slash_box.get_visible())

                # Typing '/' opens menu with all built-in commands
                buf.insert_at_cursor("/")
                self.assertTrue(app._slash_active)
                self.assertTrue(app.slash_box.get_visible())
                self.assertEqual(len(app._slash_matches), len(quicknote.SLASH_COMMANDS))

                # Typing 'h' filters, Down selects second item ('h2'), Enter inserts without saving
                buf.insert_at_cursor("h")
                self.assertEqual(app._slash_matches[0]["id"], "h1")
                self.assertEqual(app._slash_matches[1]["id"], "h2")
                self.assertTrue(app._on_entry_key_pressed(None, quicknote.Gdk.KEY_Down, 0, 0))
                self.assertTrue(app._on_entry_key_pressed(None, quicknote.Gdk.KEY_Return, 0, 0))
                self.assertFalse(app._slash_active)
                self.assertFalse(app.slash_box.get_visible())
                self.assertEqual(app._get_entry_text(), "## ")
                self.assertEqual(list(notes_dir.glob("*.md")), [])

                # Escape closes slash menu without dismissing the main window
                buf.insert_at_cursor("Title\n/code")
                self.assertTrue(app._slash_active)
                with mock.patch.object(app, "_cancel") as m_cancel:
                    self.assertTrue(app._on_key_pressed(None, quicknote.Gdk.KEY_Escape, 0, 0))
                    m_cancel.assert_not_called()
                self.assertFalse(app._slash_active)
                self.assertFalse(app.slash_box.get_visible())

                # Tab accepts command and places cursor inside fenced code block
                app._clear_entry_text()
                buf.insert_at_cursor("/code")
                self.assertTrue(app._slash_active)
                self.assertTrue(app._on_entry_key_pressed(None, quicknote.Gdk.KEY_Tab, 0, 0))
                self.assertEqual(app._get_entry_text(), "```\n\n```")
                cursor_off = buf.get_iter_at_mark(buf.get_insert()).get_offset()
                self.assertEqual(cursor_off, 4)

                # File paths do not trigger slash menu
                app._clear_entry_text()
                buf.insert_at_cursor("/home/user")
                self.assertFalse(app._slash_active)
                self.assertFalse(app.slash_box.get_visible())

                # Left-to-right text selection ending in /todo must not open slash menu
                app._clear_entry_text()
                buf.set_text("hello /todo")
                buf.select_range(buf.get_end_iter(), buf.get_start_iter())
                self.assertFalse(app._slash_active)

                # Cursor placed mid-word (/to|do) must not trigger slash menu
                app._clear_entry_text()
                buf.set_text("/todo")
                buf.place_cursor(buf.get_iter_at_offset(3))
                self.assertFalse(app._slash_active)

                # Escape dismisses current slash token; typing more chars in same token stays dismissed
                app._clear_entry_text()
                buf.insert_at_cursor("/to")
                self.assertTrue(app._slash_active)
                app._on_key_pressed(None, quicknote.Gdk.KEY_Escape, 0, 0)
                self.assertFalse(app._slash_active)
                buf.insert_at_cursor("d")
                self.assertFalse(app._slash_active)
                # Starting a new slash token after whitespace opens the menu again
                buf.insert_at_cursor(" /h1")
                self.assertTrue(app._slash_active)

                # Shift+Down and Ctrl+Enter are not hijacked as slash menu navigation/accept
                self.assertFalse(
                    app._on_entry_key_pressed(
                        None,
                        quicknote.Gdk.KEY_Down,
                        0,
                        quicknote.Gdk.ModifierType.SHIFT_MASK,
                    )
                )

                # IME preedit immediately hides an active slash menu
                app._on_preedit_changed(app.entry, "ㅎ")
                self.assertFalse(app._slash_active)
                app._on_preedit_changed(app.entry, "")

                # App save preserves literal \n in loaded config note_template (no double unescape)
                app._clear_entry_text()
                cfg_tpl = quicknote.Config(
                    notes_dir=notes_dir,
                    notify=False,
                    daily_note=False,
                    note_template=r"Keep \n literal: {content}",
                )
                app.update_config(cfg_tpl)
                buf.set_text("hello")
                app._on_entry_activate(app.entry)
                saved_files = sorted(notes_dir.glob("*.md"))
                self.assertEqual(len(saved_files), 1)
                self.assertEqual(
                    saved_files[0].read_text(encoding="utf-8"),
                    "Keep \\n literal: hello\n",
                )
            finally:
                if app.window is not None:
                    app.window.destroy()


if __name__ == "__main__":
    unittest.main()
