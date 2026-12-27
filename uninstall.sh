#!/usr/bin/env bash
set -euo pipefail

APP_NAME="QuickNote"
INSTALL_DIR="${HOME}/.local/bin"
CONFIG_DIR="${HOME}/.config/quicknote"
DESKTOP_FILE="${HOME}/.local/share/applications/net.local.quicknote.desktop"
DBUS_SERVICE_FILE="${HOME}/.local/share/dbus-1/services/net.local.quicknote.service"
SYSTEMD_UNIT="${HOME}/.config/systemd/user/quicknote.service"
ICON_FILE="${HOME}/.local/share/icons/hicolor/scalable/apps/quicknote.svg"
DATA_DIR="${HOME}/.local/share/quicknote"

echo "==> Uninstalling ${APP_NAME}..."

# 1. Stop and disable background daemon if present
if command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; then
    systemctl --user disable --now quicknote.service 2>/dev/null || true
fi
if [[ -x "${INSTALL_DIR}/quicknote" ]]; then
    "${INSTALL_DIR}/quicknote" --quit 2>/dev/null || true
fi

# 2. Unregister KDE global shortcut if running under KDE
if [[ "${XDG_CURRENT_DESKTOP:-}" =~ KDE|Plasma ]] && command -v python3 >/dev/null 2>&1; then
    python3 - <<'PY' || true
import gi
gi.require_version('Gio', '2.0')
from gi.repository import Gio, GLib
try:
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    bus.call_sync(
        'org.kde.kglobalaccel',
        '/kglobalaccel',
        'org.kde.KGlobalAccel',
        'unregister',
        GLib.Variant('(ss)', ('net.local.quicknote.desktop', '_launch')),
        None, Gio.DBusCallFlags.NONE, 3000, None
    )
    print("Unregistered KDE global shortcut.")
except Exception as e:
    print(f"KDE unregister note: {e}")
PY
    if command -v kwriteconfig6 >/dev/null 2>&1; then
        kwriteconfig6 --file kglobalshortcutsrc --group services --group net.local.quicknote.desktop --delete-group 2>/dev/null || true
    fi
    if command -v kbuildsycoca6 >/dev/null 2>&1; then
        kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
    fi
fi

# 3. Remove files
rm -f "${SYSTEMD_UNIT}"
if command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; then
    systemctl --user daemon-reload 2>/dev/null || true
fi
echo "    Removed systemd service: ${SYSTEMD_UNIT}"

rm -f "${DBUS_SERVICE_FILE}"
echo "    Removed D-Bus service: ${DBUS_SERVICE_FILE}"

rm -f "${INSTALL_DIR}/quicknote"
echo "    Removed binary: ${INSTALL_DIR}/quicknote"

rm -f "${DESKTOP_FILE}"
echo "    Removed desktop entry: ${DESKTOP_FILE}"

rm -f "${ICON_FILE}"
echo "    Removed icon: ${ICON_FILE}"

rm -rf "${DATA_DIR}"
echo "    Removed app assets: ${DATA_DIR}"

# 4. Optional: Ask whether to remove config and notes
REPLY="n"
read -rp "Do you want to remove configuration (${CONFIG_DIR}) and notes (~/Documents/QuickNotes)? [y/N] " -n 1 -r || REPLY="n"
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    rm -rf "${CONFIG_DIR}"
    echo "    Removed config: ${CONFIG_DIR}"
    echo "    Note: ~/Documents/QuickNotes was preserved for your safety (delete manually if desired)."
else
    echo "    Preserved config and notes."
fi

echo "==> Uninstallation complete."
