#!/usr/bin/env python3
"""Unit tests for the Windows port core logic (windows/core.py)."""

from __future__ import annotations

import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from windows import core  # noqa: E402


class TestWindowsCore(unittest.TestCase):
    def test_slugify(self):
        self.assertEqual(core.slugify("Hello World!"), "hello-world")
        self.assertEqual(core.slugify("  Buy 3x Milk & Eggs...  "), "buy-3x-milk-eggs")
        self.assertEqual(core.slugify("안녕 세상 123"), "안녕-세상-123")
        self.assertEqual(core.slugify("---"), "note")
        self.assertEqual(core.slugify(""), "note")
        self.assertLessEqual(len(core.slugify("a" * 100, max_length=20)), 20)

    def test_sanitize_filename_windows_rules(self):
        # Illegal Windows characters replaced with '-'
        self.assertEqual(
            core._sanitize_filename('a<b>c:d"e/f\\g|h?i*j.md'),
            "a-b-c-d-e-f-g-h-i-j.md",
        )
        # Path traversal & control chars stripped
        self.assertEqual(core._sanitize_filename("../secret\x00\r\n.md"), "secret.md")
        # Windows reserved device names guarded
        self.assertEqual(core._sanitize_filename("CON.md"), "CON-note.md")
        self.assertEqual(core._sanitize_filename("nul.txt"), "nul-note.txt")
        self.assertEqual(core._sanitize_filename("COM1"), "COM1-note")
        self.assertEqual(core._sanitize_filename("lpt9.md"), "lpt9-note.md")
        # Trailing dots/spaces stripped
        self.assertEqual(core._sanitize_filename("  hello.md  "), "hello.md")
        self.assertEqual(core._sanitize_filename("..."), "")

    def test_render_filename_and_reserved_name(self):
        now = dt.datetime(2026, 12, 25, 11, 45, 30)
        stem, ext = core._render_filename("Quick thought", now)
        self.assertEqual(stem, "2026-12-25_114530_quick-thought")
        self.assertEqual(ext, ".md")

        stem_res, ext_res = core._render_filename("CON", now, filename_pattern="{slug}.md")
        self.assertEqual(stem_res, "con-note")
        self.assertEqual(ext_res, ".md")

        # Broken format string falls back cleanly to default pattern
        stem_fb, ext_fb = core._render_filename("Fallback note", now, filename_pattern="{missing}")
        self.assertEqual(stem_fb, "2026-12-25_114530_fallback-note")
        self.assertEqual(ext_fb, ".md")

    def test_render_note_content_template(self):
        now = dt.datetime(2026, 12, 25, 11, 45, 30)
        self.assertEqual(core._render_note_content("Plain note", now), "Plain note\n")

        tpl = r"---\ncreated: {datetime}\ntitle: {title}\n---\n\n{content}"
        rendered = core._render_note_content("Line 1\nLine 2", now, note_template=tpl)
        self.assertEqual(
            rendered,
            "---\ncreated: 2026-12-25T11:45:30\ntitle: Line 1\n---\n\nLine 1\nLine 2\n",
        )

        # Invalid template falls back to raw text
        self.assertEqual(
            core._render_note_content("Raw text", now, note_template="{unknown_token}"),
            "Raw text\n",
        )

    def test_save_note_and_collision(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            notes_dir = Path(tmpdir)
            now = dt.datetime(2026, 12, 25, 14, 30, 15)

            p1 = core.save_note(notes_dir, "Buy milk and bread", now=now)
            self.assertTrue(p1.is_file())
            self.assertEqual(p1.name, "2026-12-25_143015_buy-milk-and-bread.md")
            self.assertEqual(p1.read_text(encoding="utf-8"), "Buy milk and bread\n")

            p2 = core.save_note(notes_dir, "Buy milk and bread", now=now)
            self.assertTrue(p2.is_file())
            self.assertEqual(p2.name, "2026-12-25_143015_buy-milk-and-bread-2.md")

            with self.assertRaises(ValueError):
                core.save_note(notes_dir, "   \n\t ")

    def test_append_daily_note_multiline_and_no_trailing_newline(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            notes_dir = Path(tmpdir) / "nested"
            t1 = dt.datetime(2026, 12, 25, 9, 5, 10)
            t2 = dt.datetime(2026, 12, 25, 16, 45, 0)

            p1 = core.append_daily_note(notes_dir, "Morning standup", now=t1)
            self.assertEqual(p1.name, "2026-12-25.md")
            self.assertEqual(p1.read_text(encoding="utf-8"), "- 09:05 Morning standup\n")

            # Remove trailing newline to verify prefix insertion
            p1.write_bytes(b"# Daily Log")
            p2 = core.append_daily_note(notes_dir, "  \nFirst line\nSecond line", now=t2)
            self.assertEqual(p1, p2)
            self.assertEqual(
                p2.read_text(encoding="utf-8"),
                "# Daily Log\n- 16:45 First line\n  Second line\n",
            )

            with self.assertRaises(ValueError):
                core.append_daily_note(notes_dir, "   ")

    def test_default_config_path_windows_and_override(self):
        with mock.patch.dict(os.environ, {"QUICKNOTE_CONFIG": "/tmp/custom-qn.ini"}, clear=False):
            self.assertEqual(core.default_config_path(), Path("/tmp/custom-qn.ini"))

        env_win = {"APPDATA": r"C:\Users\Alice\AppData\Roaming"}
        with (
            mock.patch.object(sys, "platform", "win32"),
            mock.patch.dict(os.environ, env_win, clear=True),
        ):
            result = core.default_config_path()
            self.assertTrue(str(result).endswith("QuickNote/config.ini") or str(result).endswith("QuickNote\\config.ini"))
            self.assertIn("AppData", str(result))

    def test_parse_ini_preserves_windows_drive_letter(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = Path(tmpdir) / "config.ini"
            cfg_path.write_text(
                "# comment\n"
                "; semicolon comment\n"
                "[general]\n"
                "notes_dir = C:\\Users\\Alice\\Documents\\QuickNotes\n"
                "hotkey = ctrl + alt + n\n"
                "daily_note = false\n"
                "start_with_windows = yes\n"
                "[appearance]\n"
                "width = 600\n"
                "opacity = 0.80\n"
                "theme = catppuccin\n",
                encoding="utf-8",
            )
            sections = core._parse_ini_fast(cfg_path)
            self.assertEqual(
                sections["general"]["notes_dir"],
                r"C:\Users\Alice\Documents\QuickNotes",
            )
            loaded = core.load_config(cfg_path)
            self.assertEqual(loaded.hotkey, "Ctrl+Alt+N")
            self.assertFalse(loaded.daily_note)
            self.assertTrue(loaded.start_with_windows)
            self.assertEqual(loaded.width, 600)
            self.assertAlmostEqual(loaded.opacity, 0.80)
            self.assertEqual(loaded.theme, "catppuccin")

    def test_save_and_reload_config_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = Path(tmpdir) / "config.ini"
            notes_dir = Path(tmpdir) / "MyNotes"
            cfg = core.Config(
                notes_dir=notes_dir,
                width=640,
                opacity=0.75,
                theme="light",
                close_on_blur=False,
                notify=False,
                daily_note=False,
                filename_pattern="{timestamp}_{slug}.md",
                note_template="# {title}\n\n{content}",
                hotkey="Shift+Win+Q",
                start_with_windows=True,
                source=cfg_path,
            )
            core.save_config_file(cfg)
            loaded = core.load_config(cfg_path)
            self.assertEqual(loaded, cfg)

            with self.assertRaises(AttributeError):
                loaded.width = 400  # type: ignore[misc]

    def test_config_clamping_and_invalid_values(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = Path(tmpdir) / "config.ini"
            cfg_path.write_text(
                "[general]\n"
                "hotkey = NotAValidHotkey\n"
                "[appearance]\n"
                "width = 9999\n"
                "opacity = 0.05\n"
                "theme = nonexistent\n",
                encoding="utf-8",
            )
            loaded = core.load_config(cfg_path)
            self.assertEqual(loaded.width, core.MAX_WIDTH)
            self.assertEqual(loaded.opacity, core.MIN_OPACITY)
            self.assertEqual(loaded.theme, core.DEFAULT_THEME)
            self.assertEqual(loaded.hotkey, core.DEFAULT_HOTKEY)

    def test_parse_and_format_hotkey(self):
        mods, vk = core.parse_hotkey("Ctrl+Space")
        self.assertEqual(mods, core.MOD_CONTROL)
        self.assertEqual(vk, 0x20)
        self.assertEqual(core.format_hotkey("ctrl + space"), "Ctrl+Space")

        mods, vk = core.parse_hotkey("shift+alt+ctrl+f12")
        self.assertEqual(mods, core.MOD_CONTROL | core.MOD_ALT | core.MOD_SHIFT)
        self.assertEqual(vk, 0x7B)
        self.assertEqual(core.format_hotkey("shift+alt+ctrl+f12"), "Ctrl+Alt+Shift+F12")

        mods, vk = core.parse_hotkey("Win+N")
        self.assertEqual(mods, core.MOD_WIN)
        self.assertEqual(vk, ord("N"))
        self.assertEqual(core.format_hotkey("super+n"), "Win+N")

        # Literal '+' key
        mods, vk = core.parse_hotkey("Ctrl++")
        self.assertEqual(mods, core.MOD_CONTROL)
        self.assertEqual(vk, 0xBB)

        # Invalid hotkeys
        for bad in ("", "Space", "Ctrl", "Ctrl+Shift", "Ctrl+A+B", "Ctrl+UnknownKey"):
            with self.assertRaises(ValueError, msg=f"Should reject {bad!r}"):
                core.parse_hotkey(bad)

    def test_ipc_server_name_stability(self):
        n1 = core.ipc_server_name("/tmp/a/config.ini")
        n2 = core.ipc_server_name("/tmp/a/config.ini")
        n3 = core.ipc_server_name("/tmp/b/config.ini")
        self.assertTrue(n1.startswith("quicknote-"))
        self.assertEqual(n1, n2)
        self.assertNotEqual(n1, n3)
        # Case-insensitive matching for Windows paths
        self.assertEqual(
            core.ipc_server_name("/tmp/AppData/Config.ini"),
            core.ipc_server_name("/tmp/appdata/config.ini"),
        )

    def test_build_qss_all_themes(self):
        for theme_key in core.THEMES:
            cfg = core.Config(
                notes_dir=Path("/tmp/notes"),
                width=520,
                opacity=0.88,
                theme=theme_key,
            )
            qss = core.build_qss(cfg)
            self.assertIn("QFrame#qnCard", qss)
            self.assertIn("QFrame#qnField", qss)
            self.assertIn("QPlainTextEdit#qnEntry", qss)
            self.assertIn("QFrame#qnPrefsCard", qss)
            self.assertIn("rgba(", qss)
            self.assertNotIn("box-shadow", qss)

    def test_display_path(self):
        home = Path.home()
        self.assertEqual(core._display_path(home), "~")
        sub = home / "Documents" / "QuickNotes"
        self.assertTrue(core._display_path(sub).startswith("~"))
        outside = Path("/opt/notes")
        self.assertEqual(core._display_path(outside), os.path.normpath("/opt/notes"))

    def test_bom_nan_colon_and_long_filename(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = Path(tmpdir) / "config.ini"
            cfg_path.write_bytes(
                "\ufeff[general]\n"
                "daily_note = false\n"
                "note_template: a=b\n"
                "[appearance]\n"
                "opacity = nan\n".encode("utf-8")
            )
            loaded = core.load_config(cfg_path)
            self.assertFalse(loaded.daily_note)
            self.assertEqual(loaded.note_template, "a=b")
            self.assertAlmostEqual(loaded.opacity, core.DEFAULT_OPACITY)

            # Template with literal escaped newline round-trips cleanly and saves without double-unescape
            cfg = core.Config(
                notes_dir=Path(tmpdir),
                note_template=r"literal \n seq: {content}",
                source=cfg_path,
            )
            core.save_config_file(cfg)
            reloaded = core.load_config(cfg_path)
            self.assertEqual(reloaded.note_template, r"literal \n seq: {content}")
            saved_tpl = core.save_note(
                Path(tmpdir),
                "hi",
                note_template=reloaded.note_template,
                unescape_template=False,
            )
            self.assertEqual(saved_tpl.read_text(encoding="utf-8"), "literal \\n seq: hi\n")

            # Overlong filename pattern is truncated safely below OS limits
            saved = core.save_note(Path(tmpdir), "long", filename_pattern="a" * 300 + ".md")
            self.assertTrue(saved.is_file())
            self.assertLessEqual(len(saved.name.encode("utf-8")), 210)
            self.assertTrue(saved.name.endswith(".md"))


if __name__ == "__main__":
    unittest.main()
