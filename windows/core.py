#!/usr/bin/env python3
"""Platform-independent core logic for QuickNote (Windows port).

Contains configuration parsing/saving, Windows-safe Markdown note persistence,
global hotkey parsing/formatting, IPC naming, themes, and Qt Style Sheet (QSS)
generation. Intentionally free of PySide6/Win32 imports so unit tests can run
on any OS.
"""

from __future__ import annotations

import configparser
import datetime as dt
import math
import os
import re
import sys
import unicodedata
import zlib
from pathlib import Path

APP_ID = "net.local.quicknote"
APP_NAME = "QuickNote"
VERSION = "1.15.0"

DEFAULT_NOTES_DIR = "~/Documents/QuickNotes"
DEFAULT_WIDTH = 520
DEFAULT_OPACITY = 0.88
DEFAULT_THEME = "obsidian"
DEFAULT_HOTKEY = "Ctrl+Space"
DEFAULT_FILENAME_PATTERN = "{date}_{time}_{slug}.md"
DEFAULT_NOTE_TEMPLATE = ""
CARD_MARGIN = 20
MIN_WIDTH, MAX_WIDTH = 380, 900
MIN_OPACITY, MAX_OPACITY = 0.45, 1.0

THEMES: dict[str, dict[str, str]] = {
    "obsidian": {
        "label": "Obsidian Dark",
        "card_bg_rgb": "28, 28, 28",
        "card_grad": "none",
        "card_border": "#333333",
        "card_shadow": "0 10px 24px rgba(0, 0, 0, 0.56), 0 2px 6px rgba(0, 0, 0, 0.38)",
        "fg": "#dadada",
        "accent": "#a68af9",
        "title_fg": "#dadada",
        "badge_fg": "#c5b6fc",
        "badge_bg": "rgba(138, 92, 245, 0.20)",
        "badge_border": "rgba(166, 138, 249, 0.34)",
        "icon_btn_fg": "#b3b3b3",
        "icon_btn_active_bg": "rgba(138, 92, 245, 0.24)",
        "field_bg": "#232323",
        "field_border": "#333333",
        "field_shadow": "inset 0 1px 2px rgba(0, 0, 0, 0.26)",
        "field_focus_bg": "#232323",
        "field_focus_border": "#8a5cf5",
        "field_focus_ring": "rgba(138, 92, 245, 0.22)",
        "field_error_border": "rgba(251, 70, 76, 0.75)",
        "field_error_ring": "rgba(251, 70, 76, 0.16)",
        "selection_bg": "rgba(138, 92, 245, 0.33)",
        "selection_fg": "#ffffff",
        "placeholder_fg": "#666666",
        "folder_icon_fg": "#a68af9",
        "path_fg": "#b3b3b3",
        "hint_fg": "#999999",
        "key_bg": "rgba(138, 92, 245, 0.12)",
        "key_border": "rgba(166, 138, 249, 0.28)",
        "status_error_fg": "#fb464c",
        "status_error_bg": "rgba(251, 70, 76, 0.14)",
        "status_error_border": "rgba(251, 70, 76, 0.30)",
        "status_hint_fg": "#e0de71",
        "status_hint_bg": "rgba(224, 222, 113, 0.10)",
        "status_hint_border": "rgba(224, 222, 113, 0.24)",
        "prefs_bg": "#1c1c1c",
        "prefs_grad": "none",
        "prefs_border": "#333333",
        "prefs_label_fg": "#b3b3b3",
        "prefs_input_bg": "#2e2e2e",
        "prefs_input_border": "#3f3f3f",
        "prefs_focus_ring": "rgba(138, 92, 245, 0.22)",
        "switch_bg": "#3f3f3f",
        "switch_border": "#3f3f3f",
        "switch_checked_bg": "#8a5cf5",
        "btn_bg": "#333333",
        "btn_border": "#3f3f3f",
        "btn_hover_bg": "#3f3f3f",
        "btn_hover_border": "#555555",
        "suggested_bg": "#8a5cf5",
        "suggested_fg": "#ffffff",
        "suggested_border": "#8a5cf5",
        "suggested_hover_bg": "#a68af9",
        "suggested_active_bg": "#7852ee",
    },
    "light": {
        "label": "Light",
        "card_bg_rgb": "250, 250, 252",
        "card_grad": "linear-gradient(180deg, rgba(124, 58, 237, 0.05), rgba(255, 255, 255, 0.0) 38%)",
        "card_border": "rgba(124, 58, 237, 0.20)",
        "card_shadow": "0 10px 24px rgba(15, 23, 42, 0.16), 0 2px 6px rgba(15, 23, 42, 0.10)",
        "fg": "#1e1e24",
        "accent": "#7c3aed",
        "title_fg": "#1e1e24",
        "badge_fg": "#6d28d9",
        "badge_bg": "rgba(124, 58, 237, 0.10)",
        "badge_border": "rgba(124, 58, 237, 0.28)",
        "icon_btn_fg": "rgba(75, 75, 90, 0.82)",
        "icon_btn_active_bg": "rgba(124, 58, 237, 0.18)",
        "field_bg": "#ffffff",
        "field_border": "rgba(30, 30, 36, 0.14)",
        "field_shadow": "inset 0 1px 2px rgba(15, 23, 42, 0.06)",
        "field_focus_bg": "#ffffff",
        "field_focus_border": "rgba(124, 58, 237, 0.72)",
        "field_focus_ring": "rgba(124, 58, 237, 0.16)",
        "field_error_border": "rgba(225, 29, 72, 0.75)",
        "field_error_ring": "rgba(225, 29, 72, 0.14)",
        "selection_bg": "rgba(124, 58, 237, 0.25)",
        "selection_fg": "#1e1e24",
        "placeholder_fg": "rgba(100, 100, 118, 0.78)",
        "folder_icon_fg": "rgba(124, 58, 237, 0.85)",
        "path_fg": "rgba(71, 71, 86, 0.92)",
        "hint_fg": "rgba(100, 100, 118, 0.88)",
        "key_bg": "rgba(124, 58, 237, 0.08)",
        "key_border": "rgba(124, 58, 237, 0.24)",
        "status_error_fg": "#9f1239",
        "status_error_bg": "rgba(225, 29, 72, 0.10)",
        "status_error_border": "rgba(225, 29, 72, 0.28)",
        "status_hint_fg": "#854d0e",
        "status_hint_bg": "rgba(234, 179, 8, 0.14)",
        "status_hint_border": "rgba(202, 138, 4, 0.30)",
        "prefs_bg": "#fafafc",
        "prefs_grad": "linear-gradient(180deg, rgba(124, 58, 237, 0.04), rgba(255, 255, 255, 0.0) 32%)",
        "prefs_border": "rgba(124, 58, 237, 0.20)",
        "prefs_label_fg": "#4a4a5a",
        "prefs_input_bg": "#f4f4f8",
        "prefs_input_border": "#d4d4df",
        "prefs_focus_ring": "rgba(124, 58, 237, 0.20)",
        "switch_bg": "#d4d4df",
        "switch_border": "#c0c0cf",
        "switch_checked_bg": "#7c3aed",
        "btn_bg": "#f4f4f8",
        "btn_border": "#d4d4df",
        "btn_hover_bg": "#eaeaf2",
        "btn_hover_border": "rgba(124, 58, 237, 0.40)",
        "suggested_bg": "#7c3aed",
        "suggested_fg": "#ffffff",
        "suggested_border": "#6d28d9",
        "suggested_hover_bg": "#6d28d9",
        "suggested_active_bg": "#5b21b6",
    },
    "catppuccin": {
        "label": "Catppuccin Mocha",
        "card_bg_rgb": "30, 30, 46",
        "card_grad": "linear-gradient(180deg, rgba(203, 166, 247, 0.07), rgba(30, 30, 46, 0.0) 38%)",
        "card_border": "rgba(203, 166, 247, 0.24)",
        "card_shadow": "0 10px 24px rgba(17, 17, 27, 0.60), 0 2px 6px rgba(17, 17, 27, 0.42)",
        "fg": "#cdd6f4",
        "accent": "#cba6f7",
        "title_fg": "#cdd6f4",
        "badge_fg": "#b4befe",
        "badge_bg": "rgba(203, 166, 247, 0.16)",
        "badge_border": "rgba(203, 166, 247, 0.34)",
        "icon_btn_fg": "rgba(166, 173, 200, 0.85)",
        "icon_btn_active_bg": "rgba(203, 166, 247, 0.24)",
        "field_bg": "rgba(24, 24, 37, 0.72)",
        "field_border": "rgba(180, 190, 254, 0.14)",
        "field_shadow": "inset 0 1px 2px rgba(17, 17, 27, 0.32)",
        "field_focus_bg": "rgba(24, 24, 37, 0.88)",
        "field_focus_border": "rgba(203, 166, 247, 0.76)",
        "field_focus_ring": "rgba(203, 166, 247, 0.18)",
        "field_error_border": "rgba(243, 139, 168, 0.80)",
        "field_error_ring": "rgba(243, 139, 168, 0.18)",
        "selection_bg": "rgba(203, 166, 247, 0.34)",
        "selection_fg": "#cdd6f4",
        "placeholder_fg": "rgba(166, 173, 200, 0.70)",
        "folder_icon_fg": "rgba(180, 190, 254, 0.85)",
        "path_fg": "#a6adc8",
        "hint_fg": "rgba(166, 173, 200, 0.86)",
        "key_bg": "rgba(180, 190, 254, 0.12)",
        "key_border": "rgba(203, 166, 247, 0.26)",
        "status_error_fg": "#f38ba8",
        "status_error_bg": "rgba(243, 139, 168, 0.14)",
        "status_error_border": "rgba(243, 139, 168, 0.32)",
        "status_hint_fg": "#f9e2af",
        "status_hint_bg": "rgba(249, 226, 175, 0.12)",
        "status_hint_border": "rgba(249, 226, 175, 0.28)",
        "prefs_bg": "#1e1e2e",
        "prefs_grad": "linear-gradient(180deg, rgba(203, 166, 247, 0.05), rgba(30, 30, 46, 0.0) 32%)",
        "prefs_border": "rgba(203, 166, 247, 0.24)",
        "prefs_label_fg": "#a6adc8",
        "prefs_input_bg": "#181825",
        "prefs_input_border": "#45475a",
        "prefs_focus_ring": "rgba(203, 166, 247, 0.22)",
        "switch_bg": "#313244",
        "switch_border": "#45475a",
        "switch_checked_bg": "#cba6f7",
        "btn_bg": "#313244",
        "btn_border": "#45475a",
        "btn_hover_bg": "#45475a",
        "btn_hover_border": "rgba(203, 166, 247, 0.44)",
        "suggested_bg": "#cba6f7",
        "suggested_fg": "#1e1e2e",
        "suggested_border": "#b4befe",
        "suggested_hover_bg": "#b4befe",
        "suggested_active_bg": "#a683e8",
    },
    "adwaita": {
        "label": "System / Adwaita",
        "card_bg_rgb": "36, 36, 36",
        "card_grad": "linear-gradient(180deg, rgba(53, 132, 228, 0.06), rgba(36, 36, 36, 0.0) 38%)",
        "card_border": "rgba(255, 255, 255, 0.14)",
        "card_shadow": "0 10px 24px rgba(0, 0, 0, 0.52), 0 2px 6px rgba(0, 0, 0, 0.36)",
        "fg": "#deddda",
        "accent": "#3584e4",
        "title_fg": "#ffffff",
        "badge_fg": "#99c1f1",
        "badge_bg": "rgba(53, 132, 228, 0.18)",
        "badge_border": "rgba(53, 132, 228, 0.40)",
        "icon_btn_fg": "rgba(222, 221, 218, 0.80)",
        "icon_btn_active_bg": "rgba(53, 132, 228, 0.28)",
        "field_bg": "rgba(48, 48, 48, 0.85)",
        "field_border": "rgba(255, 255, 255, 0.12)",
        "field_shadow": "inset 0 1px 2px rgba(0, 0, 0, 0.22)",
        "field_focus_bg": "#303030",
        "field_focus_border": "rgba(53, 132, 228, 0.85)",
        "field_focus_ring": "rgba(53, 132, 228, 0.24)",
        "field_error_border": "rgba(224, 27, 36, 0.80)",
        "field_error_ring": "rgba(224, 27, 36, 0.20)",
        "selection_bg": "rgba(53, 132, 228, 0.42)",
        "selection_fg": "#ffffff",
        "placeholder_fg": "rgba(192, 191, 188, 0.72)",
        "folder_icon_fg": "rgba(98, 160, 234, 0.90)",
        "path_fg": "rgba(222, 221, 218, 0.88)",
        "hint_fg": "rgba(192, 191, 188, 0.82)",
        "key_bg": "rgba(255, 255, 255, 0.08)",
        "key_border": "rgba(255, 255, 255, 0.18)",
        "status_error_fg": "#ff7b63",
        "status_error_bg": "rgba(224, 27, 36, 0.16)",
        "status_error_border": "rgba(246, 97, 81, 0.34)",
        "status_hint_fg": "#f8e45c",
        "status_hint_bg": "rgba(246, 211, 45, 0.12)",
        "status_hint_border": "rgba(248, 228, 92, 0.28)",
        "prefs_bg": "#242424",
        "prefs_grad": "linear-gradient(180deg, rgba(53, 132, 228, 0.05), rgba(36, 36, 36, 0.0) 32%)",
        "prefs_border": "rgba(255, 255, 255, 0.14)",
        "prefs_label_fg": "#deddda",
        "prefs_input_bg": "#303030",
        "prefs_input_border": "#454545",
        "prefs_focus_ring": "rgba(53, 132, 228, 0.26)",
        "switch_bg": "#3d3d3d",
        "switch_border": "#505050",
        "switch_checked_bg": "#3584e4",
        "btn_bg": "#303030",
        "btn_border": "#454545",
        "btn_hover_bg": "#3d3d3d",
        "btn_hover_border": "rgba(53, 132, 228, 0.50)",
        "suggested_bg": "#3584e4",
        "suggested_fg": "#ffffff",
        "suggested_border": "#62a0ea",
        "suggested_hover_bg": "#4a93eb",
        "suggested_active_bg": "#1c71d8",
    },
}

# Win32 RegisterHotKey constants
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

_MODIFIER_MAP: dict[str, tuple[int, str]] = {
    "ctrl": (MOD_CONTROL, "Ctrl"),
    "control": (MOD_CONTROL, "Ctrl"),
    "alt": (MOD_ALT, "Alt"),
    "shift": (MOD_SHIFT, "Shift"),
    "win": (MOD_WIN, "Win"),
    "super": (MOD_WIN, "Win"),
    "meta": (MOD_WIN, "Win"),
}

_MODIFIER_ORDER = (
    (MOD_CONTROL, "Ctrl"),
    (MOD_ALT, "Alt"),
    (MOD_SHIFT, "Shift"),
    (MOD_WIN, "Win"),
)

_VK_MAP: dict[str, tuple[int, str]] = {
    "space": (0x20, "Space"),
    "tab": (0x09, "Tab"),
    "enter": (0x0D, "Enter"),
    "return": (0x0D, "Enter"),
    "esc": (0x1B, "Esc"),
    "escape": (0x1B, "Esc"),
    "insert": (0x2D, "Insert"),
    "ins": (0x2D, "Insert"),
    "delete": (0x2E, "Delete"),
    "del": (0x2E, "Delete"),
    "home": (0x24, "Home"),
    "end": (0x23, "End"),
    "pageup": (0x21, "PageUp"),
    "pgup": (0x21, "PageUp"),
    "pagedown": (0x22, "PageDown"),
    "pgdn": (0x22, "PageDown"),
    "left": (0x25, "Left"),
    "up": (0x26, "Up"),
    "right": (0x27, "Right"),
    "down": (0x28, "Down"),
    ";": (0xBA, ";"),
    "semicolon": (0xBA, ";"),
    "=": (0xBB, "="),
    "equal": (0xBB, "="),
    ",": (0xBC, ","),
    "comma": (0xBC, ","),
    "-": (0xBD, "-"),
    "minus": (0xBD, "-"),
    ".": (0xBE, "."),
    "period": (0xBE, "."),
    "/": (0xBF, "/"),
    "slash": (0xBF, "/"),
    "`": (0xC0, "`"),
    "grave": (0xC0, "`"),
    "backtick": (0xC0, "`"),
    "[": (0xDB, "["),
    "\\": (0xDC, "\\"),
    "backslash": (0xDC, "\\"),
    "]": (0xDD, "]"),
    "'": (0xDE, "'"),
    "quote": (0xDE, "'"),
}

for _i in range(1, 13):
    _VK_MAP[f"f{_i}"] = (0x6F + _i, f"F{_i}")
for _ch in "abcdefghijklmnopqrstuvwxyz":
    _VK_MAP[_ch] = (ord(_ch.upper()), _ch.upper())
for _ch in "0123456789":
    _VK_MAP[_ch] = (ord(_ch), _ch)

_WINDOWS_RESERVED_NAMES = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{i}" for i in range(1, 10)}
    | {f"LPT{i}" for i in range(1, 10)}
)

_WINDOWS_ILLEGAL_CHARS_RE = re.compile(r'[<>:"/\\|?*]')


def _debug(message: str) -> None:
    if os.environ.get("QUICKNOTE_DEBUG"):
        print(f"[quicknote] {message}", file=sys.stderr, flush=True)


# ---------------------------------------------------------------------------
# Paths & IPC naming
# ---------------------------------------------------------------------------

def default_config_path() -> Path:
    override = os.environ.get("QUICKNOTE_CONFIG")
    if override:
        return Path(os.path.expanduser(override))
    if sys.platform == "win32" or os.name == "nt":
        appdata = os.environ.get("APPDATA")
        if appdata:
            return Path(appdata) / "QuickNote" / "config.ini"
        return Path.home() / "AppData" / "Roaming" / "QuickNote" / "config.ini"
    xdg = os.environ.get("XDG_CONFIG_HOME")
    if xdg and os.path.isabs(xdg):
        return Path(xdg) / "quicknote" / "config.ini"
    return Path.home() / ".config" / "quicknote" / "config.ini"


def ipc_server_name(config_path: str | Path | None = None) -> str:
    cfg = os.path.abspath(
        os.fspath(config_path) if config_path is not None else os.fspath(default_config_path())
    )
    key = cfg.lower().encode("utf-8", "surrogateescape")
    tag = f"{zlib.crc32(key) & 0xFFFFFFFF:08x}"
    return f"quicknote-{tag}"


def _display_path(path: Path) -> str:
    home = os.path.normpath(os.path.expanduser("~"))
    path_str = os.path.normpath(os.fspath(path))
    if path_str.lower() == home.lower() if (sys.platform == "win32" or os.name == "nt") else path_str == home:
        return "~"
    prefix = home + os.sep
    matches = (
        path_str.lower().startswith(prefix.lower())
        if (sys.platform == "win32" or os.name == "nt")
        else path_str.startswith(prefix)
    )
    if matches:
        rel = path_str[len(prefix):]
        return f"~{os.sep}{rel}" if os.name == "nt" else f"~/{rel}"
    return path_str


# ---------------------------------------------------------------------------
# Hotkey parsing & formatting
# ---------------------------------------------------------------------------

def _split_hotkey(hotkey_str: str) -> tuple[int, str]:
    raw = (hotkey_str or "").strip()
    if not raw:
        raise ValueError("Hotkey cannot be empty")

    # Handle literal '+' key when written like "Ctrl++" or "Ctrl+Alt++"
    normalized = raw.replace("++", "+PLUS")
    parts = [p.strip() for p in normalized.split("+") if p.strip()]
    if not parts:
        raise ValueError("Hotkey cannot be empty")

    mods = 0
    key_token: str | None = None
    for part in parts:
        low = part.lower()
        if low in _MODIFIER_MAP:
            mods |= _MODIFIER_MAP[low][0]
        else:
            if key_token is not None:
                raise ValueError(f"Multiple non-modifier keys in hotkey: {raw!r}")
            key_token = "equal" if part == "PLUS" else low

    if key_token is None:
        raise ValueError(f"Hotkey must include a non-modifier key: {raw!r}")
    if mods == 0:
        raise ValueError(f"Hotkey must include at least one modifier (Ctrl, Alt, Shift, Win): {raw!r}")
    if key_token not in _VK_MAP:
        raise ValueError(f"Unsupported hotkey key: {key_token!r}")

    return mods, key_token


def parse_hotkey(hotkey_str: str) -> tuple[int, int]:
    """Parse a human-readable hotkey like 'Ctrl+Space' into (modifiers, vk_code)."""
    mods, key_token = _split_hotkey(hotkey_str)
    vk, _ = _VK_MAP[key_token]
    return mods, vk


def format_hotkey(hotkey_str: str) -> str:
    """Return canonical hotkey label like 'Ctrl+Alt+N'."""
    mods, key_token = _split_hotkey(hotkey_str)
    _, canonical_key = _VK_MAP[key_token]
    parts = [label for bit, label in _MODIFIER_ORDER if mods & bit]
    parts.append(canonical_key)
    return "+".join(parts)


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

class Config:
    __slots__ = (
        "notes_dir",
        "width",
        "opacity",
        "theme",
        "close_on_blur",
        "notify",
        "daily_note",
        "filename_pattern",
        "note_template",
        "hotkey",
        "start_with_windows",
        "source",
    )

    def __init__(
        self,
        notes_dir: Path,
        width: int = DEFAULT_WIDTH,
        opacity: float = DEFAULT_OPACITY,
        close_on_blur: bool = True,
        notify: bool = True,
        source: Path | None = None,
        theme: str = DEFAULT_THEME,
        daily_note: bool = True,
        filename_pattern: str = DEFAULT_FILENAME_PATTERN,
        note_template: str = DEFAULT_NOTE_TEMPLATE,
        hotkey: str = DEFAULT_HOTKEY,
        start_with_windows: bool = False,
    ) -> None:
        object.__setattr__(self, "notes_dir", notes_dir)
        object.__setattr__(self, "width", width)
        object.__setattr__(self, "opacity", opacity)
        object.__setattr__(self, "theme", theme)
        object.__setattr__(self, "close_on_blur", close_on_blur)
        object.__setattr__(self, "notify", notify)
        object.__setattr__(self, "daily_note", daily_note)
        object.__setattr__(self, "filename_pattern", filename_pattern or DEFAULT_FILENAME_PATTERN)
        object.__setattr__(
            self,
            "note_template",
            note_template if note_template is not None else DEFAULT_NOTE_TEMPLATE,
        )
        object.__setattr__(self, "hotkey", hotkey or DEFAULT_HOTKEY)
        object.__setattr__(self, "start_with_windows", bool(start_with_windows))
        object.__setattr__(self, "source", source)

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError("Config is immutable")

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Config):
            return NotImplemented
        return (
            self.notes_dir == other.notes_dir
            and self.width == other.width
            and self.opacity == other.opacity
            and self.theme == other.theme
            and self.close_on_blur == other.close_on_blur
            and self.notify == other.notify
            and self.daily_note == other.daily_note
            and self.filename_pattern == other.filename_pattern
            and self.note_template == other.note_template
            and self.hotkey == other.hotkey
            and self.start_with_windows == other.start_with_windows
            and self.source == other.source
        )

    def __repr__(self) -> str:
        return (
            f"Config(notes_dir={self.notes_dir!r}, width={self.width!r}, "
            f"opacity={self.opacity!r}, theme={self.theme!r}, "
            f"close_on_blur={self.close_on_blur!r}, notify={self.notify!r}, "
            f"daily_note={self.daily_note!r}, filename_pattern={self.filename_pattern!r}, "
            f"note_template={self.note_template!r}, hotkey={self.hotkey!r}, "
            f"start_with_windows={self.start_with_windows!r}, source={self.source!r})"
        )


def _as_bool(value: str, fallback: bool) -> bool:
    lowered = value.strip().lower()
    if lowered in {"1", "true", "yes", "on"}:
        return True
    if lowered in {"0", "false", "no", "off"}:
        return False
    return fallback


def _resolve_notes_dir(value: str | None) -> Path:
    raw = (value or "").strip() or DEFAULT_NOTES_DIR
    expanded = os.path.expandvars(os.path.expanduser(raw))
    path = Path(expanded)
    if not path.is_absolute():
        path = Path.home() / path
    return path


def _parse_ini_fast(path: Path) -> dict[str, dict[str, str]]:
    """Lightweight INI reader that preserves Windows drive letters (C:\\...)."""
    sections: dict[str, dict[str, str]] = {}
    current: dict[str, str] | None = None
    with open(path, "r", encoding="utf-8-sig") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line or line[0] in "#;":
                continue
            if line[0] == "[" and line[-1] == "]":
                section_name = line[1:-1].strip()
                current = sections.setdefault(section_name, {})
                continue
            if current is None:
                continue
            eq_idx = line.find("=")
            colon_idx = line.find(":")
            # Ignore colons that are Windows drive-letter prefixes (e.g. C:\Notes)
            if colon_idx != -1 and line[colon_idx + 1 : colon_idx + 2] in ("\\", "/"):
                colon_idx = -1
            if eq_idx == -1 and colon_idx == -1:
                continue
            if eq_idx != -1 and (colon_idx == -1 or eq_idx < colon_idx):
                sep = eq_idx
            else:
                sep = colon_idx
            key = line[:sep].strip().lower()
            if key:
                current[key] = line[sep + 1 :].strip()
    return sections


def _escape_template(template: str) -> str:
    normalized = template.replace("\r\n", "\n").replace("\r", "\n")
    return normalized.replace("\\n", "\\\\n").replace("\n", "\\n")


def _unescape_template(template: str) -> str:
    if "\\n" not in template:
        return template

    def _replace(match: re.Match[str]) -> str:
        backslashes = match.group(1)
        half = len(backslashes) // 2
        if len(backslashes) % 2 == 1:
            return ("\\" * half) + "\n"
        return ("\\" * half) + "n"

    return re.sub(r"(\\+)n", _replace, template)


def load_config(path: Path | None = None) -> Config:
    config_file = path if path is not None else default_config_path()
    notes_dir = _resolve_notes_dir(None)
    width = DEFAULT_WIDTH
    opacity = DEFAULT_OPACITY
    close_on_blur = True
    notify = True
    daily_note = True
    filename_pattern = DEFAULT_FILENAME_PATTERN
    note_template = DEFAULT_NOTE_TEMPLATE
    hotkey = DEFAULT_HOTKEY
    start_with_windows = False

    sections: dict[str, dict[str, str]] = {}
    try:
        if os.path.isfile(config_file):
            sections = _parse_ini_fast(config_file)
    except (OSError, UnicodeError) as exc:
        _debug(f"could not read config {config_file}: {exc}")

    general = sections.get("general", {})
    appearance = sections.get("appearance", {})

    try:
        notes_dir = _resolve_notes_dir(general.get("notes_dir"))
    except Exception as exc:
        _debug(f"invalid notes_dir: {exc}")

    try:
        width = max(MIN_WIDTH, min(MAX_WIDTH, int(appearance.get("width", DEFAULT_WIDTH))))
    except (TypeError, ValueError):
        width = DEFAULT_WIDTH

    try:
        opacity = float(appearance.get("opacity", DEFAULT_OPACITY))
        opacity = max(MIN_OPACITY, min(MAX_OPACITY, opacity)) if math.isfinite(opacity) else DEFAULT_OPACITY
    except (TypeError, ValueError):
        opacity = DEFAULT_OPACITY

    raw_theme = appearance.get("theme", DEFAULT_THEME).strip().lower()
    theme = raw_theme if raw_theme in THEMES else DEFAULT_THEME

    close_on_blur = _as_bool(general.get("close_on_blur", "true"), True)
    notify = _as_bool(general.get("notify", "true"), True)
    daily_note = _as_bool(general.get("daily_note", "true"), True)
    start_with_windows = _as_bool(general.get("start_with_windows", "false"), False)

    raw_pattern = general.get("filename_pattern", "").strip()
    if raw_pattern:
        filename_pattern = raw_pattern

    raw_template = general.get("note_template", "")
    if raw_template:
        note_template = _unescape_template(raw_template)

    raw_hotkey = general.get("hotkey", "").strip()
    if raw_hotkey:
        try:
            hotkey = format_hotkey(raw_hotkey)
        except ValueError:
            hotkey = DEFAULT_HOTKEY

    return Config(
        notes_dir=notes_dir,
        width=width,
        opacity=opacity,
        close_on_blur=close_on_blur,
        notify=notify,
        source=config_file,
        theme=theme,
        daily_note=daily_note,
        filename_pattern=filename_pattern,
        note_template=note_template,
        hotkey=hotkey,
        start_with_windows=start_with_windows,
    )


def save_config_file(config: Config, raw_notes_dir_str: str | None = None) -> None:
    config_file = config.source or default_config_path()
    config_file.parent.mkdir(parents=True, exist_ok=True)

    parser = configparser.ConfigParser(interpolation=None)
    if config_file.is_file():
        try:
            parser.read(config_file, encoding="utf-8-sig")
        except Exception:
            pass

    if not parser.has_section("general"):
        parser.add_section("general")
    if not parser.has_section("appearance"):
        parser.add_section("appearance")

    notes_str = raw_notes_dir_str if raw_notes_dir_str is not None else str(config.notes_dir)
    parser.set("general", "notes_dir", notes_str)
    parser.set("general", "close_on_blur", "true" if config.close_on_blur else "false")
    parser.set("general", "notify", "true" if config.notify else "false")
    parser.set("general", "daily_note", "true" if config.daily_note else "false")
    parser.set("general", "filename_pattern", config.filename_pattern or DEFAULT_FILENAME_PATTERN)
    parser.set("general", "note_template", _escape_template(config.note_template))
    parser.set("general", "hotkey", config.hotkey or DEFAULT_HOTKEY)
    parser.set("general", "start_with_windows", "true" if config.start_with_windows else "false")

    parser.set("appearance", "width", str(config.width))
    parser.set("appearance", "opacity", f"{config.opacity:.2f}")
    parser.set("appearance", "theme", config.theme)

    try:
        with open(config_file, "w", encoding="utf-8") as f:
            parser.write(f)
        _debug(f"saved config to {config_file}")
    except OSError as exc:
        _debug(f"failed to save config: {exc}")


# ---------------------------------------------------------------------------
# Note saving (Windows-safe)
# ---------------------------------------------------------------------------

def slugify(text: str, max_length: int = 48) -> str:
    normalized = unicodedata.normalize("NFKC", text).strip().lower()
    slug = re.sub(r"[^\w]+", "-", normalized, flags=re.UNICODE)
    slug = slug.replace("_", "-")
    slug = re.sub(r"-{2,}", "-", slug).strip("-")
    if len(slug) > max_length:
        slug = slug[:max_length].rstrip("-")
    return slug or "note"


def _first_non_empty_line(text: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped
    return text.strip()


def _sanitize_filename(name: str) -> str:
    name = name.replace("\x00", "").replace("\r", "").replace("\n", "")
    while ".." in name:
        name = name.replace("..", "")
    name = _WINDOWS_ILLEGAL_CHARS_RE.sub("-", name)
    name = name.strip().strip(".- ")
    if not name:
        return ""
    stem_check = name.split(".", 1)[0].strip().upper()
    if stem_check in _WINDOWS_RESERVED_NAMES:
        if "." in name:
            head, tail = name.split(".", 1)
            name = f"{head}-note.{tail}"
        else:
            name = f"{name}-note"
    return name


def _render_filename(
    text: str,
    now: dt.datetime,
    filename_pattern: str | None = None,
) -> tuple[str, str]:
    tokens = {
        "date": f"{now:%Y-%m-%d}",
        "time": f"{now:%H%M%S}",
        "timestamp": f"{now:%Y%m%d%H%M%S}",
        "slug": slugify(_first_non_empty_line(text)),
        "year": f"{now:%Y}",
        "month": f"{now:%m}",
        "day": f"{now:%d}",
        "hour": f"{now:%H}",
        "minute": f"{now:%M}",
        "second": f"{now:%S}",
    }

    pattern = (filename_pattern or "").strip() or DEFAULT_FILENAME_PATTERN
    try:
        rendered = pattern.format(**tokens)
    except (KeyError, ValueError, IndexError, AttributeError, TypeError):
        rendered = DEFAULT_FILENAME_PATTERN.format(**tokens)

    sanitized = _sanitize_filename(rendered)
    if not sanitized:
        sanitized = _sanitize_filename(DEFAULT_FILENAME_PATTERN.format(**tokens))

    stem, ext = sanitized, ".md"
    if "." in sanitized:
        cand_stem, ext_part = sanitized.rsplit(".", 1)
        if cand_stem and re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,7}", ext_part):
            stem, ext = cand_stem, f".{ext_part}"
    # Keep filenames safely under common 255-byte filesystem limits (reserving collision suffix).
    max_stem_bytes = 200
    encoded = stem.encode("utf-8")
    if len(encoded) > max_stem_bytes:
        stem = encoded[:max_stem_bytes].decode("utf-8", "ignore").rstrip(".- ") or "note"
    return stem, ext


def _render_note_content(
    text: str,
    now: dt.datetime,
    note_template: str | None = None,
    *,
    unescape: bool = True,
) -> str:
    if not note_template or not note_template.strip():
        return text if text.endswith("\n") else text + "\n"

    template = _unescape_template(note_template) if unescape else note_template
    tokens = {
        "content": text,
        "text": text,
        "title": _first_non_empty_line(text),
        "date": f"{now:%Y-%m-%d}",
        "time": f"{now:%H:%M}",
        "datetime": f"{now:%Y-%m-%dT%H:%M:%S}",
        "timestamp": f"{now:%Y%m%d%H%M%S}",
    }
    try:
        rendered = template.format(**tokens)
    except (KeyError, ValueError, IndexError, AttributeError, TypeError):
        rendered = text
    return rendered if rendered.endswith("\n") else rendered + "\n"


def save_note(
    notes_dir: Path,
    text: str,
    now: dt.datetime | None = None,
    filename_pattern: str | None = None,
    note_template: str | None = None,
    *,
    unescape_template: bool = True,
) -> Path:
    if not text.strip():
        raise ValueError("empty note")

    now = now or dt.datetime.now()
    notes_dir = Path(notes_dir).expanduser()
    notes_dir.mkdir(parents=True, exist_ok=True)

    stem, ext = _render_filename(text, now, filename_pattern=filename_pattern)
    content = _render_note_content(
        text, now, note_template=note_template, unescape=unescape_template
    )

    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_CLOEXEC", 0)
    for counter in range(1, 10_000):
        suffix = "" if counter == 1 else f"-{counter}"
        path = notes_dir / f"{stem}{suffix}{ext}"
        try:
            fd = os.open(path, flags, 0o666)
        except FileExistsError:
            continue

        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
        except BaseException:
            try:
                path.unlink()
            except OSError:
                pass
            raise
        return path

    raise OSError("could not find an unused filename")


def append_daily_note(notes_dir: Path, text: str, now: dt.datetime | None = None) -> Path:
    if not text.strip():
        raise ValueError("empty note")

    now = now or dt.datetime.now()
    notes_dir = Path(notes_dir).expanduser()
    notes_dir.mkdir(parents=True, exist_ok=True)

    lines = text.strip().splitlines()
    entry_lines = [f"- {now:%H:%M} {lines[0]}"]
    for line in lines[1:]:
        entry_lines.append(f"  {line}" if line.strip() else "")
    entry = "\n".join(entry_lines) + "\n"

    path = notes_dir / f"{now:%Y-%m-%d}.md"
    flags = (
        os.O_RDWR
        | os.O_CREAT
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_BINARY", 0)
    )
    fd = os.open(path, flags, 0o666)
    with os.fdopen(fd, "r+b") as handle:
        handle.seek(0, os.SEEK_END)
        size = handle.tell()
        prefix = b""
        if size > 0:
            handle.seek(-1, os.SEEK_END)
            if handle.read(1) != b"\n":
                prefix = b"\n"
        handle.seek(0, os.SEEK_END)
        handle.write(prefix + entry.encode("utf-8"))
        handle.flush()
        os.fsync(handle.fileno())
    return path


# ---------------------------------------------------------------------------
# Qt Style Sheet (QSS) theming
# ---------------------------------------------------------------------------

def build_qss(config: Config) -> str:
    """Build a Qt6 stylesheet matching the Linux GTK4 themes."""
    alpha = max(MIN_OPACITY, min(MAX_OPACITY, config.opacity))
    t = THEMES.get(config.theme, THEMES[DEFAULT_THEME])
    rgb = t["card_bg_rgb"]
    return f"""
QWidget#qnOuter {{
    background: transparent;
}}

QFrame#qnCard {{
    background-color: rgba({rgb}, {alpha:.3f});
    border: 1px solid {t["card_border"]};
    border-radius: 16px;
    color: {t["fg"]};
    font-family: "Segoe UI", "Inter", "Noto Sans", sans-serif;
}}

QLabel#qnTitle {{
    color: {t["title_fg"]};
    font-size: 13px;
    font-weight: 700;
    background: transparent;
}}

QPushButton#qnBadge {{
    color: {t["badge_fg"]};
    background-color: {t["badge_bg"]};
    border: 1px solid {t["badge_border"]};
    border-radius: 10px;
    padding: 2px 9px;
    font-size: 10px;
    font-weight: 700;
}}

QPushButton#qnBadge:hover {{
    background-color: {t["icon_btn_active_bg"]};
    border-color: {t["field_focus_border"]};
}}

QPushButton#qnBadge[mode="new-file"] {{
    color: {t["prefs_label_fg"]};
    background-color: {t["key_bg"]};
    border-color: {t["key_border"]};
}}

QPushButton#qnBadge[mode="new-file"]:hover {{
    background-color: {t["btn_hover_bg"]};
    border-color: {t["btn_hover_border"]};
}}

QPushButton#qnIconBtn {{
    background: transparent;
    border: none;
    color: {t["icon_btn_fg"]};
    border-radius: 8px;
    padding: 4px 6px;
    font-size: 14px;
}}

QPushButton#qnIconBtn:hover {{
    background-color: {t["badge_bg"]};
    color: {t["badge_fg"]};
}}

QPushButton#qnIconBtn:pressed {{
    background-color: {t["icon_btn_active_bg"]};
}}

QFrame#qnField {{
    background-color: {t["field_bg"]};
    border: 1px solid {t["field_border"]};
    border-radius: 12px;
}}

QFrame#qnField[focused="true"] {{
    background-color: {t["field_focus_bg"]};
    border: 1px solid {t["field_focus_border"]};
}}

QFrame#qnField[error="true"] {{
    border: 1px solid {t["field_error_border"]};
}}

QPlainTextEdit#qnEntry {{
    background: transparent;
    border: none;
    padding: 2px 0px;
    color: {t["title_fg"]};
    selection-background-color: {t["selection_bg"]};
    selection-color: {t["selection_fg"]};
    font-size: 17px;
    font-weight: 500;
    font-family: "Segoe UI", "Inter", "Noto Sans", sans-serif;
}}

QLabel#qnFolderIcon {{
    color: {t["folder_icon_fg"]};
    background: transparent;
    font-size: 13px;
}}

QLabel#qnPath {{
    color: {t["path_fg"]};
    font-size: 12px;
    background: transparent;
}}

QLabel#qnHint {{
    color: {t["hint_fg"]};
    font-size: 12px;
    background: transparent;
}}

QLabel#qnKey {{
    color: {t["badge_fg"]};
    background-color: {t["key_bg"]};
    border: 1px solid {t["key_border"]};
    border-bottom-width: 2px;
    border-radius: 6px;
    padding: 1px 6px;
    font-size: 10px;
    font-weight: 700;
}}

QLabel#qnStatus {{
    border-radius: 10px;
    padding: 7px 11px;
    font-size: 12px;
}}

QLabel#qnStatus[kind="error"] {{
    color: {t["status_error_fg"]};
    background-color: {t["status_error_bg"]};
    border: 1px solid {t["status_error_border"]};
}}

QLabel#qnStatus[kind="hint"] {{
    color: {t["status_hint_fg"]};
    background-color: {t["status_hint_bg"]};
    border: 1px solid {t["status_hint_border"]};
}}

QFrame#qnPrefsCard {{
    background-color: {t["prefs_bg"]};
    color: {t["fg"]};
    border: 1px solid {t["prefs_border"]};
    border-radius: 16px;
    font-family: "Segoe UI", "Inter", "Noto Sans", sans-serif;
}}

QFrame#qnPrefsCard QLabel {{
    color: {t["prefs_label_fg"]};
    background: transparent;
    font-size: 12px;
}}

QFrame#qnPrefsCard QLabel#qnTitle {{
    color: {t["title_fg"]};
    font-size: 14px;
    font-weight: 700;
}}

QFrame#qnPrefsCard QLabel#qnHint {{
    color: {t["hint_fg"]};
    font-size: 12px;
}}

QFrame#qnPrefsCard QLabel#qnKey {{
    color: {t["badge_fg"]};
    background-color: {t["key_bg"]};
    border: 1px solid {t["key_border"]};
    border-bottom-width: 2px;
    border-radius: 6px;
    padding: 1px 6px;
    font-size: 10px;
    font-weight: 700;
}}

QFrame#qnPrefsCard QLineEdit,
QFrame#qnPrefsCard QSpinBox,
QFrame#qnPrefsCard QDoubleSpinBox,
QFrame#qnPrefsCard QComboBox {{
    background-color: {t["prefs_input_bg"]};
    color: {t["title_fg"]};
    border: 1px solid {t["prefs_input_border"]};
    border-radius: 8px;
    padding: 5px 9px;
    selection-background-color: {t["selection_bg"]};
    selection-color: {t["selection_fg"]};
}}

QFrame#qnPrefsCard QLineEdit:focus,
QFrame#qnPrefsCard QSpinBox:focus,
QFrame#qnPrefsCard QDoubleSpinBox:focus,
QFrame#qnPrefsCard QComboBox:focus {{
    border: 1px solid {t["accent"]};
}}

QFrame#qnPrefsCard QComboBox::drop-down {{
    border: none;
    width: 22px;
}}

QFrame#qnPrefsCard QComboBox QAbstractItemView {{
    background-color: {t["prefs_bg"]};
    color: {t["fg"]};
    border: 1px solid {t["prefs_border"]};
    selection-background-color: {t["suggested_bg"]};
    selection-color: {t["suggested_fg"]};
    outline: none;
}}

QFrame#qnPrefsCard QCheckBox {{
    color: {t["fg"]};
    spacing: 8px;
}}

QFrame#qnPrefsCard QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border-radius: 5px;
    border: 1px solid {t["switch_border"]};
    background-color: {t["switch_bg"]};
}}

QFrame#qnPrefsCard QCheckBox::indicator:checked {{
    background-color: {t["switch_checked_bg"]};
    border-color: {t["accent"]};
}}

QFrame#qnPrefsCard QPushButton {{
    background-color: {t["btn_bg"]};
    color: {t["fg"]};
    border: 1px solid {t["btn_border"]};
    border-radius: 8px;
    padding: 6px 14px;
    font-weight: 500;
}}

QFrame#qnPrefsCard QPushButton:hover {{
    background-color: {t["btn_hover_bg"]};
    border-color: {t["btn_hover_border"]};
}}

QFrame#qnPrefsCard QPushButton#qnPrimaryBtn {{
    background-color: {t["suggested_bg"]};
    color: {t["suggested_fg"]};
    border: 1px solid {t["suggested_border"]};
    font-weight: 600;
}}

QFrame#qnPrefsCard QPushButton#qnPrimaryBtn:hover {{
    background-color: {t["suggested_hover_bg"]};
}}

QFrame#qnPrefsCard QPushButton#qnPrimaryBtn:pressed {{
    background-color: {t["suggested_active_bg"]};
}}

QScrollBar:vertical {{
    background: transparent;
    width: 6px;
    margin: 2px 0;
}}

QScrollBar::handle:vertical {{
    background: {t["badge_border"]};
    border-radius: 3px;
    min-height: 20px;
}}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical,
QScrollBar::sub-page:vertical {{
    background: none;
    height: 0;
}}
"""
