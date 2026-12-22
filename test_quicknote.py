#!/usr/bin/env python3
import datetime as dt
import os
import socket
import tempfile
import threading
import unittest
from pathlib import Path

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
            handled = prefs._on_key_pressed(None, quicknote.Gdk.KEY_Escape, 0, 0)
            self.assertTrue(handled)
            self.assertFalse(app._prefs_open)
            self.assertIsNone(app._prefs_dialog)
        finally:
            prefs.destroy()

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


if __name__ == "__main__":
    unittest.main()
