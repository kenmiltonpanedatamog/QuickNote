# QuickNote

A lightning-fast, Obsidian-themed Markdown quick-capture popup for Linux desktops.

Press **`Ctrl+Space`** anywhere, type a note, and press **`Enter`**. QuickNote saves it atomically as a timestamped `.md` file directly into your notes folder (or Obsidian vault inbox) and gets out of your way. Press **`Escape`** to cancel.

---

## Features

- **Near-Instant Wake-Up (< 25 ms)**: Runs as a tiny pre-warmed background daemon (`quicknote --daemon`, ~28 MB RAM) via `systemd --user` and D-Bus activation (`DBusActivatable=true`), with a pre-realized GTK 4 window and zero-GTK-import CLI fast-path.
- **Obsidian Dark Theme**: Translucent charcoal (`#1e1e1e`) and amethyst violet (`#8a5cf5` / `#a882ff`) floating card UI designed to feel right at home alongside Obsidian—complete with a matching themed Preferences dialog.
- **Fast Cold Start Too**: Defaults to GTK 4's Cairo renderer (`GSK_RENDERER=cairo`) to skip GPU shader compilation stalls and lazy-loads non-essential modules, cutting standalone cold starts by ~4×.
- **Built-In Live Preferences**: Click the gear icon in the popup header to adjust your notes folder, card width, transparency, close-on-blur behavior, and notifications without editing files. External edits to `config.ini` also hot-reload automatically.
- **Wayland Layer Shell & X11 Support**: Uses `gtk4-layer-shell` for guaranteed centered overlays on Wayland compositors supporting `wlr-layer-shell`, with automatic fallback for other Wayland compositors and X11.
- **Obsidian-Friendly Markdown Filenames**: Saves notes as `YYYY-MM-DD_HHMMSS_slug.md` with full Unicode/multilingual support and collision-safe atomic file creation (`O_EXCL`, appending `-2`, `-3`, etc. if needed).

---

## System Specifications & Compatibility

### Core Requirements
| Component | Requirement | Notes |
| --- | --- | --- |
| **OS** | Linux | Tested on Arch/CachyOS; compatible with all modern distributions |
| **Python** | 3.10+ | Standard library only (besides PyGObject) |
| **UI Toolkit** | GTK 4 + PyGObject | Required |
| **Wayland Overlay** | `gtk4-layer-shell` | Optional (recommended on wlroots/KWin Wayland for centered overlay) |
| **Notifications** | `notify-send` (`libnotify`) | Optional (silently skipped if unavailable) |
| **Service Manager** | `systemd --user` | Optional (falls back to D-Bus activation or WM autostart on non-systemd distros) |

### Desktop Environment & Compositor Matrix
| Environment | Display Server | Popup UI | Background Daemon | Global Shortcut (`Ctrl+Space`) |
| --- | --- | --- | --- | --- |
| **KDE Plasma 6** | Wayland / X11 | Full support | Auto-installed (`systemd` + D-Bus) | Auto-registered via `KGlobalAccel` |
| **Hyprland / Sway / Niri / River** | Wayland | Full overlay (`gtk4-layer-shell`) | Auto-installed (`systemd` / D-Bus) | Add 1-line bind in WM config |
| **GNOME** | Wayland / X11 | Supported (compositor-placed on Wayland\*) | Auto-installed (`systemd` + D-Bus) | Bind in Settings → Keyboard |
| **XFCE / Cinnamon / MATE / i3 / Openbox** | X11 | Full support | Auto-installed (`systemd` / D-Bus) | Bind in DE/WM shortcut settings |
| **Non-systemd (Void, Artix, Alpine, Gentoo OpenRC)** | Wayland / X11 | Full support | D-Bus activation or WM autostart | Bind in DE/WM shortcut settings |

> \*GNOME's Mutter compositor does not implement the `wlr-layer-shell` protocol, so QuickNote runs as an undecorated floating GTK 4 window positioned by Mutter.

### Installing System Dependencies

Install GTK 4 and PyGObject for your distribution before running `./install.sh`:

- **Arch / CachyOS / Manjaro**:
  ```bash
  sudo pacman -S python gtk4 python-gobject libnotify
  # Optional (for Wayland layer-shell centering):
  sudo pacman -S gtk4-layer-shell
  ```
- **Debian / Ubuntu (22.04+) / Pop!_OS / Mint**:
  ```bash
  sudo apt install python3 gir1.2-gtk-4.0 python3-gi libnotify-bin
  # Optional (Debian 13+ / Ubuntu 24.04+):
  sudo apt install libgtk4-layer-shell0 gir1.2-gtk4layershell-1.0
  ```
- **Fedora**:
  ```bash
  sudo dnf install python3 gtk4 python3-gobject libnotify
  # Optional:
  sudo dnf install gtk4-layer-shell
  ```
- **openSUSE Tumbleweed / Leap**:
  ```bash
  sudo zypper install python3 gtk4 python3-gobject libnotify-tools
  ```
- **Void Linux**:
  ```bash
  sudo xbps-install -S python3 gtk4 python3-gobject libnotify
  ```
- **Alpine Linux**:
  ```bash
  sudo apk add python3 gtk4.0 py3-gobject3 libnotify
  ```

---

## Installation

```bash
git clone https://github.com/your-username/quicknote.git
cd quicknote
./install.sh
```

What `./install.sh` sets up:
1. Installs the executable to `~/.local/bin/quicknote` and icon to `~/.local/share/icons/hicolor/scalable/apps/quicknote.svg`.
2. Creates a default config at `~/.config/quicknote/config.ini` (preserving any existing config).
3. Installs `~/.local/share/applications/net.local.quicknote.desktop` (`DBusActivatable=true`) and D-Bus service `~/.local/share/dbus-1/services/net.local.quicknote.service`.
4. Enables and starts `~/.config/systemd/user/quicknote.service` if `systemd --user` is available.
5. Registers `Ctrl+Space` automatically on **KDE Plasma 6**.

### Binding `Ctrl+Space` on Other Desktops / WMs

Make sure `~/.local/bin` is in your `PATH`, or use the full path `/home/<user>/.local/bin/quicknote`:

- **Hyprland** (`~/.config/hypr/hyprland.conf`):
  ```ini
  exec-once = ~/.local/bin/quicknote --daemon   # if not using systemd --user
  bind = CTRL, SPACE, exec, ~/.local/bin/quicknote
  ```
- **Sway / i3** (`~/.config/sway/config` or `~/.config/i3/config`):
  ```ini
  exec ~/.local/bin/quicknote --daemon          # if not using systemd --user
  bindsym Ctrl+space exec ~/.local/bin/quicknote
  ```
- **GNOME**: Settings → Keyboard → View and Customize Shortcuts → Custom Shortcuts → Add `~/.local/bin/quicknote` bound to `Ctrl+Space`.
- **XFCE / Cinnamon**: Settings → Keyboard → Application Shortcuts → Add `~/.local/bin/quicknote` bound to `Ctrl+Space`.

---

## Usage

1. Press **`Ctrl+Space`** (or run `quicknote`).
2. Type your Markdown note and press **`Enter`** to save.
3. Press **`Escape`** (or click outside if `close_on_blur = true`) to dismiss without saving.
4. Click the **gear icon** in the top-right to open **Preferences**.

### CLI Flags & Environment Variables

```bash
quicknote                # Wake running daemon, or launch standalone if no daemon is running
quicknote --daemon       # Start resident background daemon (used by systemd / D-Bus)
quicknote --quit         # Stop running background daemon cleanly
quicknote --no-daemon    # Bypass daemon and launch an isolated standalone window
quicknote --version      # Print version
quicknote --help         # Print usage and active config/notes paths
```

| Environment Variable | Purpose |
| --- | --- |
| `QUICKNOTE_DEBUG=1` | Print diagnostic timing and lifecycle logs to stderr |
| `QUICKNOTE_CONFIG=/path/to/config.ini` | Load an alternate config file (runs isolated from the user daemon) |
| `QUICKNOTE_NO_DAEMON=1` | Force standalone one-shot mode |
| `GSK_RENDERER=vulkan\|gl\|cairo` | Override GTK 4's renderer (defaults to `cairo` for fast startup and low RAM) |
| `QUICKNOTE_LAYER_SHELL_LIB=/path/to/lib.so` | Override `libgtk4-layer-shell` shared library path |

---

## Configuration

Settings can be edited in the Preferences dialog or directly in `~/.config/quicknote/config.ini`:

```ini
[general]
# Folder where Markdown notes are saved (supports ~ and environment variables)
# Example for Obsidian: ~/Documents/Obsidian/Inbox
notes_dir = ~/Documents/QuickNotes

# Close popup automatically when it loses focus
close_on_blur = true

# Show a desktop notification via notify-send when a note is saved
notify = true

[appearance]
# Width of the note capture card in pixels (380 - 900)
width = 560

# Card background opacity (0.45 - 1.0)
opacity = 0.88
```

---

## Porting Guide (Other Linux DEs, macOS & Windows)

QuickNote is intentionally built as a single, readable Python file ([`quicknote`](quicknote)) with a clean split between **portable core logic** and **OS/desktop integration**. Contributors porting QuickNote to another desktop environment or operating system only need to adapt the platform boundary.

### 1. What Is Already Cross-Platform
These functions in [`quicknote`](quicknote) use pure Python stdlib and can be reused as-is (or translated 1:1):
- `Config`, `_parse_ini_fast()`, `load_config()`, `save_config_file()`
- `slugify()` — Unicode NFKC normalization and safe filename generation
- `save_note()` — atomic `O_EXCL` + `fsync` Markdown file writer
- `build_css()` — Obsidian dark theme palette & design tokens (`#1e1e1e`, `#161618`, `#dcddde`, `#a882ff`, `#8a5cf5`, `#7f6df2`)

### 2. Platform Integration Points to Adapt

| Subsystem | Current Linux Implementation | What a Port Needs |
| --- | --- | --- |
| **Config Path** | `$XDG_CONFIG_HOME/quicknote/config.ini` (`~/.config/quicknote/config.ini`) | Platform-native config dir |
| **Floating Overlay UI** | GTK 4 + optional `gtk4-layer-shell` (`Layer.OVERLAY`, `KeyboardMode.EXCLUSIVE`) | Borderless, always-on-top, focus-stealing popup card |
| **Instant Daemon IPC** | Unix domain socket in `$XDG_RUNTIME_DIR` + `Gtk.Application` D-Bus | Local IPC channel to wake a resident process |
| **Background Autostart** | `systemd --user` unit + D-Bus `.service` | OS login/background agent |
| **Global Shortcut** | KDE `KGlobalAccel` D-Bus (`install.sh`) | OS/DE global hotkey registration |
| **Notifications** | `notify-send` subprocess | Native OS toast/notification API |

---

### Porting to Other Linux Desktop Environments
If you want `install.sh` to configure shortcuts and autostart automatically on additional Linux environments:
- **GNOME**: Add a `gsettings` block in [`install.sh`](install.sh) appending an entry to `org.gnome.settings-daemon.plugins.media-keys custom-keybindings` with `command="~/.local/bin/quicknote"` and `binding="<Control>space"`.
- **Non-systemd autostart**: Install an XDG Autostart file at `~/.config/autostart/quicknote-daemon.desktop` running `Exec=~/.local/bin/quicknote --daemon` when `systemctl --user` is unavailable.
- **Packaging**: Package [`quicknote`](quicknote), `assets/quicknote.svg`, the `.desktop`, D-Bus `.service`, and `quicknote.service` files for AUR (`PKGBUILD`), Flatpak, Nix (`flake.nix`), or `.deb`/`.rpm`.

---

### Porting to macOS
You have two viable paths—**keep the Python + GTK 4 codebase** (fastest port) or **build a native Swift/AppKit shell** around the same config and file format:

1. **Path A — Python + GTK 4 via Homebrew (quickest)**:
   - Install runtime: `brew install python gtk4 pygobject3`.
   - **Config path**: Default to `~/Library/Application Support/QuickNote/config.ini` (still honoring `QUICKNOTE_CONFIG`).
   - **IPC socket**: Fall back to `$TMPDIR` when `XDG_RUNTIME_DIR` is unset (macOS doesn't set `XDG_RUNTIME_DIR`).
   - **Floating focus**: Skip `gtk4-layer-shell` (already gated on `sys.platform.startswith("linux")`). To float cleanly over fullscreen Spaces, consider using PyObjC (`NSApplication` accessory activation policy + `NSPanel` floating level).
   - **Background daemon**: Install a `LaunchAgent` plist at `~/Library/LaunchAgents/net.local.quicknote.plist` with `RunAtLoad=true` and `KeepAlive=true` launching `quicknote --daemon`.
   - **Global shortcut**: Register `Ctrl+Space` (or `Option+Space` to avoid Spotlight/input-source conflicts) using Carbon `RegisterEventHotKey` via `ctypes`/PyObjC, or trigger `quicknote` via macOS Shortcuts / Hammerspoon / Raycast.
   - **Notifications**: Replace `notify-send` with `osascript -e 'display notification ...'` or `UNUserNotificationCenter` via PyObjC.

2. **Path B — Native SwiftUI / AppKit (best macOS UX)**:
   - Use a borderless `NSPanel` (`.nonactivatingPanel`, `.floating`, `.canJoinAllSpaces`) styled with the exact Obsidian palette (`#1e1e1e`, `#a882ff`, `#8a5cf5`) and `NSVisualEffectView` vibrancy.
   - Reuse the exact config schema (`config.ini`) and filename format (`YYYY-MM-DD_HHMMSS_slug.md`) so vaults stay 100% compatible across machines.

---

### Porting to Windows
Windows also has two clean paths—**MSYS2 + GTK 4** (reusing Python directly) or a **native Windows frontend** (WinUI 3 / PySide6 / Rust+Tauri / C#):

1. **Path A — Python + GTK 4 via MSYS2 (UCRT64)**:
   - Install runtime in MSYS2 UCRT64: `pacman -S mingw-w64-ucrt-x86_64-gtk4 mingw-w64-ucrt-x86_64-python-gobject`.
   - **Config path**: Use `%APPDATA%\QuickNote\config.ini` (`os.environ.get("APPDATA")`).
   - **IPC**: Windows Python supports `AF_UNIX` on Windows 10 1803+, or swap `daemon_socket_path` / `try_wake_daemon` to a Windows Named Pipe (`\\.\pipe\quicknote`) or a localhost TCP socket (`127.0.0.1`) with a per-user token.
   - **Global shortcut**: Call Win32 `user32.RegisterHotKey` (`MOD_CONTROL`, `VK_SPACE`) directly inside the daemon process via `ctypes` (no external shortcut manager needed!), and listen for `WM_HOTKEY` on a lightweight message thread that dispatches `GLib.idle_add(app._present_window)`.
   - **Overlay window**: Set `WS_EX_TOPMOST | WS_EX_TOOLWINDOW` on the popup HWND so it floats above active windows and stays hidden from the taskbar / Alt+Tab.
   - **Autostart**: Drop a shortcut or `.vbs`/`pythonw.exe` entry into `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup` (or `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`).
   - **Notifications**: Use Windows Toast notifications (`winotify` / `winrt.windows.ui.notifications`) instead of `notify-send`.
   - **Signal handling**: Guard `GLibUnix.signal_add` (already safely wrapped in `try/except`) and handle `WM_CLOSE` / tray menu quit.

2. **Path B — Native Windows App (C# WPF/WinUI 3, PySide6, or Tauri)**:
   - Implement the borderless translucent card with the same Obsidian colors (`#1e1e1e`, `#a882ff`, `#7f6df2`), `RegisterHotKey`, system tray icon, and matching `config.ini` + `YYYY-MM-DD_HHMMSS_slug.md` output.

> Contributions adding ports, desktop-environment installers, or distribution packages are welcome—please preserve the `config.ini` schema and `YYYY-MM-DD_HHMMSS_slug.md` filename convention so notes and configs remain portable across platforms.

---

## Development & Testing

```bash
# Syntax check
python3 -m py_compile quicknote

# Run unit tests
python3 -m unittest -v test_quicknote.py

# Test locally in an isolated environment (won't touch your real config or daemon)
HOME=/tmp/qn-test XDG_CONFIG_HOME=/tmp/qn-test/.config QUICKNOTE_DEBUG=1 ./quicknote
```

---

## Uninstallation

```bash
./uninstall.sh
```

This stops and disables `quicknote.service`, unregisters the KDE global shortcut, and removes the binary, icon, desktop entry, D-Bus service, and systemd unit. Your saved Markdown notes are preserved.

---

## License

MIT License.
