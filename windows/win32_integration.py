#!/usr/bin/env python3
"""Windows-native OS integration hooks for QuickNote (ctypes + winreg).

All Win32 API calls are guarded with IS_WINDOWS so this module can be safely
imported and syntax-checked on Linux/macOS without raising errors.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable

try:
    from core import APP_ID, MOD_NOREPEAT, _debug, parse_hotkey
except ImportError:
    from windows.core import APP_ID, MOD_NOREPEAT, _debug, parse_hotkey

IS_WINDOWS = sys.platform == "win32"

WM_HOTKEY = 0x0312
HOTKEY_ID = 0x514E  # "QN"
RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE_NAME = "QuickNote"


def set_app_user_model_id(app_id: str = APP_ID) -> None:
    """Set explicit Windows AppUserModelID for toast notifications and taskbar grouping."""
    if not IS_WINDOWS:
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except Exception as exc:
        _debug(f"SetCurrentProcessExplicitAppUserModelID failed: {exc}")


def force_foreground(hwnd: int) -> None:
    """Reliably bring a popup window to the foreground and focus it on Windows."""
    if not IS_WINDOWS or not hwnd:
        return
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        user32.GetForegroundWindow.restype = wintypes.HWND
        user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        user32.GetWindowThreadProcessId.restype = wintypes.DWORD
        user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
        user32.AttachThreadInput.restype = wintypes.BOOL
        user32.BringWindowToTop.argtypes = [wintypes.HWND]
        user32.BringWindowToTop.restype = wintypes.BOOL
        user32.SetForegroundWindow.argtypes = [wintypes.HWND]
        user32.SetForegroundWindow.restype = wintypes.BOOL
        user32.SetFocus.argtypes = [wintypes.HWND]
        user32.SetFocus.restype = wintypes.HWND
        kernel32.GetCurrentThreadId.restype = wintypes.DWORD

        hwnd_arg = wintypes.HWND(hwnd)
        fg_hwnd = user32.GetForegroundWindow()
        cur_tid = kernel32.GetCurrentThreadId()
        fg_tid = user32.GetWindowThreadProcessId(fg_hwnd, None) if fg_hwnd else 0

        attached = False
        if fg_tid and fg_tid != cur_tid:
            attached = bool(user32.AttachThreadInput(cur_tid, fg_tid, True))
        try:
            user32.BringWindowToTop(hwnd_arg)
            user32.SetForegroundWindow(hwnd_arg)
            user32.SetFocus(hwnd_arg)
        finally:
            if attached:
                user32.AttachThreadInput(cur_tid, fg_tid, False)
    except Exception as exc:
        _debug(f"force_foreground failed: {exc}")


def default_startup_command() -> str:
    """Build the command line used for HKCU\\...\\Run startup registration."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --tray'
    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")
    launcher = str(pythonw if pythonw.is_file() else exe)
    script = str(Path(__file__).resolve().parent / "quicknote_win.py")
    return f'"{launcher}" "{script}" --tray'


def get_start_with_windows() -> bool:
    """Return True if QuickNote is registered in HKCU Run."""
    if not IS_WINDOWS:
        return False
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, RUN_VALUE_NAME)
            return bool(str(val).strip())
    except FileNotFoundError:
        return False
    except OSError as exc:
        _debug(f"get_start_with_windows failed: {exc}")
        return False


def set_start_with_windows(enabled: bool, command: str | None = None) -> bool:
    """Enable or disable automatic launch at Windows sign-in."""
    if not IS_WINDOWS:
        return False
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            RUN_KEY_PATH,
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            if enabled:
                cmd = command if command is not None else default_startup_command()
                winreg.SetValueEx(key, RUN_VALUE_NAME, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, RUN_VALUE_NAME)
                except FileNotFoundError:
                    pass
        return True
    except OSError as exc:
        _debug(f"set_start_with_windows({enabled}) failed: {exc}")
        return False


class Win32HotkeyController:
    """Registers a system-wide Win32 hotkey and dispatches WM_HOTKEY events via Qt."""

    def __init__(self, app, callback: Callable[[], None], hotkey_id: int = HOTKEY_ID) -> None:
        self._app = app
        self._callback = callback
        self._hotkey_id = hotkey_id
        self._registered = False
        self._current_hotkey: str | None = None
        self._filter = None

    @property
    def registered(self) -> bool:
        return self._registered

    @property
    def current_hotkey(self) -> str | None:
        return self._current_hotkey

    def _ensure_filter(self) -> None:
        if self._filter is not None or not IS_WINDOWS:
            return
        import ctypes
        from ctypes import wintypes
        from PySide6.QtCore import QAbstractNativeEventFilter

        hotkey_id = self._hotkey_id
        callback = self._callback

        class _HotkeyNativeFilter(QAbstractNativeEventFilter):
            def nativeEventFilter(self, event_type, message):
                if event_type in (b"windows_generic_MSG", b"windows_dispatcher_MSG"):
                    try:
                        addr = int(message)
                        msg = ctypes.cast(addr, ctypes.POINTER(wintypes.MSG)).contents
                        if msg.message == WM_HOTKEY and msg.wParam == hotkey_id:
                            callback()
                            return True, 0
                    except Exception as exc:
                        _debug(f"nativeEventFilter error: {exc}")
                return False, 0

        self._filter = _HotkeyNativeFilter()
        self._app.installNativeEventFilter(self._filter)

    def register(self, hotkey_str: str) -> tuple[bool, str]:
        """Register or replace the global hotkey. Returns (success, error_message)."""
        mods, vk = parse_hotkey(hotkey_str)
        if not IS_WINDOWS:
            self._current_hotkey = hotkey_str
            return False, "Global Win32 hotkeys are only supported on Windows."

        import ctypes
        from ctypes import wintypes

        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
        user32.RegisterHotKey.restype = wintypes.BOOL
        user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.UnregisterHotKey.restype = wintypes.BOOL

        self._ensure_filter()
        prev_hotkey = self._current_hotkey if self._registered else None
        self.unregister()

        ctypes.set_last_error(0)
        ok = bool(user32.RegisterHotKey(None, self._hotkey_id, mods | MOD_NOREPEAT, vk))
        if ok:
            self._registered = True
            self._current_hotkey = hotkey_str
            _debug(f"registered global hotkey: {hotkey_str} (mods={mods:#x}, vk={vk:#x})")
            return True, ""

        err_code = ctypes.get_last_error()
        self._registered = False
        _debug(f"RegisterHotKey failed for {hotkey_str}: error {err_code}")

        # Restore previous working hotkey so failed edits never leave the user without one.
        if prev_hotkey is not None and prev_hotkey != hotkey_str:
            try:
                prev_mods, prev_vk = parse_hotkey(prev_hotkey)
                if user32.RegisterHotKey(None, self._hotkey_id, prev_mods | MOD_NOREPEAT, prev_vk):
                    self._registered = True
                    self._current_hotkey = prev_hotkey
            except ValueError:
                pass

        if err_code == 1409:  # ERROR_HOTKEY_ALREADY_REGISTERED
            return False, f"'{hotkey_str}' is already in use by another app."
        return False, f"Could not register '{hotkey_str}' (Win32 error {err_code})."

    def unregister(self) -> None:
        if not IS_WINDOWS or not self._registered:
            return
        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.WinDLL("user32", use_last_error=True)
            user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
            user32.UnregisterHotKey.restype = wintypes.BOOL
            user32.UnregisterHotKey(None, self._hotkey_id)
        except Exception as exc:
            _debug(f"UnregisterHotKey failed: {exc}")
        finally:
            self._registered = False

    def cleanup(self) -> None:
        self.unregister()
        if self._filter is not None and self._app is not None:
            try:
                self._app.removeNativeEventFilter(self._filter)
            except Exception:
                pass
            self._filter = None
