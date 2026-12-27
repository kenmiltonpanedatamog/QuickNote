#!/usr/bin/env bash
set -euo pipefail

APP_NAME="QuickNote"
BINARY_NAME="quicknote"
INSTALL_DIR="${HOME}/.local/bin"
CONFIG_DIR="${HOME}/.config/quicknote"
NOTES_DIR="${HOME}/Documents/QuickNotes"
DESKTOP_DIR="${HOME}/.local/share/applications"
DBUS_SERVICE_DIR="${HOME}/.local/share/dbus-1/services"
SYSTEMD_USER_DIR="${HOME}/.config/systemd/user"
ICON_DIR="${HOME}/.local/share/icons/hicolor/scalable/apps"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "==> Installing ${APP_NAME}..."

# 1. Ensure directories exist
mkdir -p "${INSTALL_DIR}"
mkdir -p "${CONFIG_DIR}"
mkdir -p "${NOTES_DIR}"
mkdir -p "${DESKTOP_DIR}"
mkdir -p "${DBUS_SERVICE_DIR}"
mkdir -p "${ICON_DIR}"

# 2. Copy binary and make executable
if [[ ! -f "${SCRIPT_DIR}/quicknote" ]]; then
    echo "Error: 'quicknote' executable not found in ${SCRIPT_DIR}" >&2
    exit 1
fi
cp "${SCRIPT_DIR}/quicknote" "${INSTALL_DIR}/${BINARY_NAME}"
chmod +x "${INSTALL_DIR}/${BINARY_NAME}"
echo "    Installed binary to ${INSTALL_DIR}/${BINARY_NAME}"

# 3. Copy icon and sound assets
if [[ -f "${SCRIPT_DIR}/assets/quicknote.svg" ]]; then
    cp "${SCRIPT_DIR}/assets/quicknote.svg" "${ICON_DIR}/quicknote.svg"
    echo "    Installed icon to ${ICON_DIR}/quicknote.svg"
fi
if [[ -d "${SCRIPT_DIR}/assets/sounds" ]]; then
    SOUNDS_DIR="${HOME}/.local/share/quicknote/sounds"
    mkdir -p "${SOUNDS_DIR}"
    cp -rf "${SCRIPT_DIR}/assets/sounds/." "${SOUNDS_DIR}/"
    echo "    Installed sound assets to ${SOUNDS_DIR}"
fi
if [[ -d "${SCRIPT_DIR}/assets/icons" ]]; then
    ICONS_SHARE_DIR="${HOME}/.local/share/quicknote/icons"
    mkdir -p "${ICONS_SHARE_DIR}"
    cp -rf "${SCRIPT_DIR}/assets/icons/." "${ICONS_SHARE_DIR}/"
    echo "    Installed UI icons to ${ICONS_SHARE_DIR}"
fi

# 4. Create default config if missing
if [[ ! -f "${CONFIG_DIR}/config.ini" ]]; then
    cat > "${CONFIG_DIR}/config.ini" <<EOF
[general]
notes_dir = ~/Documents/QuickNotes
close_on_blur = true
notify = true
daily_note = true

[appearance]
width = 520
opacity = 0.88
theme = obsidian
EOF
    echo "    Created default config at ${CONFIG_DIR}/config.ini"
else
    echo "    Config already exists at ${CONFIG_DIR}/config.ini (keeping)"
fi

# 5. Install desktop entry (with DBusActivatable for near-instant shortcut wake-up)
DESKTOP_FILE="${DESKTOP_DIR}/net.local.quicknote.desktop"
cat > "${DESKTOP_FILE}" <<EOF
[Desktop Entry]
Name=QuickNote
Comment=Quick Markdown note capture
Exec=${INSTALL_DIR}/${BINARY_NAME}
Icon=quicknote
Terminal=false
Type=Application
Categories=Utility;TextEditor;
NoDisplay=true
StartupNotify=false
DBusActivatable=true
X-KDE-GlobalAccel-CommandShortcut=true
EOF
echo "    Installed desktop entry to ${DESKTOP_FILE}"

# 6. Install systemd user daemon + D-Bus activation service for instant startup
DAEMON_ENABLED=false
DBUS_SERVICE_FILE="${DBUS_SERVICE_DIR}/net.local.quicknote.service"

if command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; then
    mkdir -p "${SYSTEMD_USER_DIR}"
    SYSTEMD_UNIT="${SYSTEMD_USER_DIR}/quicknote.service"
    cat > "${SYSTEMD_UNIT}" <<EOF
[Unit]
Description=QuickNote background daemon for instant popup launch
PartOf=graphical-session.target
After=graphical-session.target

[Service]
Type=simple
ExecStart=${INSTALL_DIR}/${BINARY_NAME} --daemon
Restart=on-failure
RestartSec=2

[Install]
WantedBy=graphical-session.target
EOF
    echo "    Installed systemd user service to ${SYSTEMD_UNIT}"

    cat > "${DBUS_SERVICE_FILE}" <<EOF
[D-BUS Service]
Name=net.local.quicknote
Exec=${INSTALL_DIR}/${BINARY_NAME} --daemon
SystemdService=quicknote.service
EOF
    echo "    Installed D-Bus service to ${DBUS_SERVICE_FILE}"

    # Stop any manually started daemon before starting systemd-managed instance
    "${INSTALL_DIR}/${BINARY_NAME}" --quit 2>/dev/null || true
    systemctl --user daemon-reload
    systemctl --user enable quicknote.service >/dev/null 2>&1 || true
    if systemctl --user restart quicknote.service; then
        DAEMON_ENABLED=true
        echo "    Started background daemon (quicknote.service)"
    fi
else
    cat > "${DBUS_SERVICE_FILE}" <<EOF
[D-BUS Service]
Name=net.local.quicknote
Exec=${INSTALL_DIR}/${BINARY_NAME} --daemon
EOF
    echo "    Installed D-Bus service to ${DBUS_SERVICE_FILE}"
fi

# 7. Update desktop database & icon cache if available
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "${DESKTOP_DIR}" 2>/dev/null || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -f -t "${HOME}/.local/share/icons/hicolor" 2>/dev/null || true
fi

# 8. Configure global shortcut (Ctrl+Space)
SHORTCUT_CONFIGURED=false

# Try KDE Plasma 6 live D-Bus registration if running under KDE Wayland/X11
if [[ "${XDG_CURRENT_DESKTOP:-}" =~ KDE|Plasma ]] && command -v python3 >/dev/null 2>&1; then
    echo "==> Configuring KDE global shortcut (Ctrl+Space)..."
    if command -v kwriteconfig6 >/dev/null 2>&1; then
        kwriteconfig6 --file kglobalshortcutsrc --group services --group net.local.quicknote.desktop --key _launch "Ctrl+Space" 2>/dev/null || true
    fi
    if command -v kbuildsycoca6 >/dev/null 2>&1; then
        kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
    fi

    if python3 - <<'PY'
import sys, gi
gi.require_version('Gio', '2.0')
from gi.repository import Gio, GLib
try:
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    bus.call_sync(
        'org.kde.kglobalaccel',
        '/kglobalaccel',
        'org.kde.KGlobalAccel',
        'doRegister',
        GLib.Variant('(as)', (['net.local.quicknote.desktop', '_launch', 'QuickNote', 'Open Quick Note'],)),
        None, Gio.DBusCallFlags.NONE, 3000, None
    )
    bus.call_sync(
        'org.kde.kglobalaccel',
        '/kglobalaccel',
        'org.kde.KGlobalAccel',
        'setShortcutKeys',
        GLib.Variant('(asa(ai)u)', (
            ['net.local.quicknote.desktop', '_launch', 'QuickNote', 'Open Quick Note'],
            [ ([67108896, 0, 0, 0],) ],
            6
        )),
        None, Gio.DBusCallFlags.NONE, 3000, None
    )
    print("KDE D-Bus shortcut registration successful.")
except Exception as e:
    print(f"KDE D-Bus registration note: {e}", file=sys.stderr)
    sys.exit(1)
PY
    then
        SHORTCUT_CONFIGURED=true
    fi
fi

echo ""
echo "========================================================="
echo "✅ QuickNote installed successfully!"
echo "========================================================="
echo "  • Binary:  ${INSTALL_DIR}/quicknote"
echo "  • Notes:   ${NOTES_DIR}"
echo "  • Config:  ${CONFIG_DIR}/config.ini"
if [[ "${DAEMON_ENABLED}" == "true" ]]; then
  echo "  • Daemon:  quicknote.service (running for instant launch)"
fi
if [[ "${SHORTCUT_CONFIGURED}" == "true" ]]; then
  echo "  • Shortcut: Ctrl+Space (registered live)"
else
  echo "  • Shortcut: Please assign Ctrl+Space to QuickNote in"
  echo "    System Settings → Shortcuts → Custom Shortcuts (or add command: ${INSTALL_DIR}/quicknote)"
fi
echo ""
echo "To test right now, run: quicknote"
echo "========================================================="
