<img src="assets/quicknote.svg" alt="QuickNote logo" width="64" />

# QuickNote

Cross-platform Markdown quick note composer with a global hotkey, daily notes, slash commands, and optional typewriter sounds.

![QuickNote floating popup showing the v1.15.0 inline slash-command palette](assets/preview.png)

## Features

- **Instant global capture** — Press `Ctrl+Space` from any app on Linux (Wayland/X11 background daemon) or Windows 10/11 (system tray app with customizable global hotkey) to jot down plain Markdown.
- **Daily Notes or New File mode** — Appends timestamped bullets to `YYYY-MM-DD.md` by default, or press `Ctrl+D` to save individual `.md` files with custom filename patterns and note templates.
- **16 built-in Markdown slash commands** *(Linux)* — Type `/` at the start of text or after whitespace for inline completions (`/todo`, `/h1`–`/h3`, `/bullet`, `/number`, `/quote`, `/callout`, `/code`, `/inline`, `/divider`, `/link`, `/table`, `/date`, `/time`, `/datetime`).
- **Clipboard image paste** *(Linux)* — Paste images with `Ctrl+V` as plain Markdown links, written only on save and respecting Obsidian's `.obsidian/app.json` attachment settings.
- **Optional typewriter sounds & feel** *(Linux)* — 4 recorded vintage typewriter packs (`1960s-mechanical`, `olivetti-lettera-22`, `ibm-selectric-ii`, `daisy-wheel`) with volume, soft-knee limiter, 65-character line bell, monospace font toggle, custom welcome text, and live `Ln · words · lines` readout.
- **Built-in themes** — Obsidian Dark, Light, Catppuccin Mocha, System / Adwaita, and Paper Cream *(Linux only)*.

## Prerequisites

- **Linux**: Python 3, GTK 4, PyGObject (`python-gobject` / `python3-gi`), `libnotify` (optional: `gtk4-layer-shell` for Wayland overlay, `pw-play`/`paplay`/`aplay` for typewriter sounds)
- **Windows**: Windows 10/11 with Python 3.10+ (for source install), or download `QuickNote.exe` from [GitHub Releases](https://github.com/kenmiltonpanedatamog/QuickNote/releases/latest)

```bash
# Arch / CachyOS / Manjaro
sudo pacman -S python gtk4 python-gobject libnotify gtk4-layer-shell

# Ubuntu / Debian / Pop!_OS / Mint
sudo apt install python3 gir1.2-gtk-4.0 python3-gi libnotify-bin

# Fedora
sudo dnf install python3 gtk4 python3-gobject libnotify gtk4-layer-shell
```

## Installation

**Linux**

```bash
git clone https://github.com/kenmiltonpanedatamog/QuickNote.git
cd QuickNote
./install.sh
```

On KDE Plasma, `Ctrl+Space` is configured automatically. On other desktops (GNOME, Hyprland, Sway, XFCE), bind `Ctrl+Space` to `~/.local/bin/quicknote`.

**Windows (PowerShell)**

```powershell
git clone https://github.com/kenmiltonpanedatamog/QuickNote.git
cd QuickNote
.\windows\install.ps1
```

Pass `-NoStartup` to skip launch at sign-in. To remove QuickNote without deleting saved notes, run `./uninstall.sh` on Linux or `.\windows\uninstall.ps1` on Windows.

## Configuration

Use the settings icon in QuickNote to configure notes folder, Daily Note mode, filename patterns, templates, theme, width/opacity, and (on Linux) welcome text, font, counts, and typewriter sounds.

- **Linux config**: `~/.config/quicknote/config.ini` (notes default to `~/Documents/QuickNotes`)
- **Windows config**: `%APPDATA%\QuickNote\config.ini` (notes default to `%USERPROFILE%\Documents\QuickNotes`)

| Variable | Description |
| --- | --- |
| `QUICKNOTE_CONFIG` | Optional Linux override for the `config.ini` path (also isolates the instance). |

## Tech Stack

- **Linux**: Python 3, GTK 4, PyGObject, `gtk4-layer-shell`, PipeWire/PulseAudio/ALSA CLI playback
- **Windows**: Python 3.10+, PySide6 (Qt 6), PyInstaller (single-file `QuickNote.exe`)

## License

MIT License
