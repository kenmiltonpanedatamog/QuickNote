<div align="center">

<img src="assets/quicknote.svg" alt="QuickNote Icon" width="84" />

# QuickNote

**Capture Markdown notes in a second — from anywhere on Linux or Windows.**

[![Latest Release](https://img.shields.io/github/v/release/kenmiltonpanedatamog/QuickNote?style=flat-square&color=8a5cf5)](https://github.com/kenmiltonpanedatamog/QuickNote/releases/latest)
![Platform Linux](https://img.shields.io/badge/Linux-Wayland%20%26%20X11-8a5cf5?style=flat-square&logo=linux&logoColor=white)
![Platform Windows](https://img.shields.io/badge/Windows-10%20%26%2011-0078d4?style=flat-square&logo=windows&logoColor=white)
![Themes](https://img.shields.io/badge/Themes-4%20Built--in-26262c?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-a882ff?style=flat-square)

<br />

<img src="assets/preview.png" alt="QuickNote floating popup window" width="760" />

</div>

---

## How It Works

<div align="center">
  <img src="assets/workflow.png" alt="Press Ctrl+Space, type and hit Enter, saved as Markdown" width="760" />
</div>

<br />

1. Press **`Ctrl + Space`** from any app to open QuickNote.
2. Type a quick thought (or press **`Shift + Enter`** for multi-line checklists and snippets) and press **`Enter`** to save.
3. Press **`Esc`** (or click outside) to close without saving.

By default, notes are appended as timestamped bullets (`- 14:30 ...`) to today's daily note — like `2026-12-25.md` — ready for **Obsidian Daily Notes**. Press **`Ctrl + D`** (or click the **DAILY** badge) anytime to save a note as its own `.md` file instead.

---

## Highlights

- **Cross-platform** — Runs smoothly on **Linux** (Wayland & X11 background daemon) and **Windows 10/11** (system tray app with native global hotkey and launch at sign-in).
- **Opens instantly** — Runs quietly in the background using very little memory, so the popup appears the moment you hit `Ctrl + Space`.
- **Daily Notes or individual files** — Appends timestamped bullets to `YYYY-MM-DD.md` by default, or switch to **New File** mode with `Ctrl + D` using custom filename patterns and templates.
- **Multi-line ready** — Starts as a sleek single line and grows smoothly as you press `Shift + Enter` for lists, links, or pasted notes.
- **Four built-in themes** — Switch between **Obsidian Dark**, **Light**, **Catppuccin Mocha**, and **System / Adwaita** right from Preferences.
- **No clutter, no lock-in** — Saves plain Markdown files straight to any folder on your computer.

---

## Install on Linux

### 1. Make sure you have the basics installed

QuickNote runs on any modern Linux desktop (Wayland or X11) with Python 3 and GTK 4.

<details>
<summary><b>Click to see install commands for your Linux distro</b></summary>

<br />

- **Arch / CachyOS / Manjaro**
  ```bash
  sudo pacman -S python gtk4 python-gobject libnotify gtk4-layer-shell
  ```
- **Ubuntu / Debian / Pop!_OS / Mint**
  ```bash
  sudo apt install python3 gir1.2-gtk-4.0 python3-gi libnotify-bin
  ```
- **Fedora**
  ```bash
  sudo dnf install python3 gtk4 python3-gobject libnotify gtk4-layer-shell
  ```
- **openSUSE**
  ```bash
  sudo zypper install python3 gtk4 python3-gobject libnotify-tools
  ```
- **Void Linux**
  ```bash
  sudo xbps-install -S python3 gtk4 python3-gobject libnotify
  ```
- **Alpine Linux**
  ```bash
  sudo apk add python3 gtk4.0 py3-gobject3 libnotify
  ```

</details>

### 2. Run the installer

```bash
git clone https://github.com/kenmiltonpanedatamog/QuickNote.git
cd QuickNote
./install.sh
```

> Prefer a tarball? Download `QuickNote-linux-*.tar.gz` from [GitHub Releases](https://github.com/kenmiltonpanedatamog/QuickNote/releases/latest), extract it, and run `./install.sh`.

On **KDE Plasma**, the `Ctrl + Space` shortcut is set up for you automatically.

<details>
<summary><b>Using GNOME, Hyprland, Sway, or XFCE? Click for shortcut setup</b></summary>

<br />

Bind `Ctrl + Space` to `~/.local/bin/quicknote`:

- **GNOME**: *Settings → Keyboard → View and Customize Shortcuts → Custom Shortcuts* → add `~/.local/bin/quicknote` with `Ctrl + Space`.
- **XFCE / Cinnamon**: *Settings → Keyboard → Application Shortcuts* → add `~/.local/bin/quicknote` with `Ctrl + Space`.
- **Hyprland** (`hyprland.conf`):
  ```ini
  bind = CTRL, SPACE, exec, ~/.local/bin/quicknote
  ```
- **Sway / i3** (`config`):
  ```ini
  bindsym Ctrl+space exec ~/.local/bin/quicknote
  ```

</details>

---

## Install on Windows

QuickNote for Windows is a native **PySide6 (Qt 6)** port with system tray integration, a customizable global hotkey (`Ctrl + Space` by default), launch-at-sign-in support, and the same four themes and Markdown format.

### Option A — Download `QuickNote.exe`

Download the latest `QuickNote.exe` from [GitHub Releases](https://github.com/kenmiltonpanedatamog/QuickNote/releases/latest) (or the **Build Windows Executable** workflow artifacts), place it anywhere you like, and run it — or place it inside `windows\` and run `.\windows\install.ps1` to set up the Start Menu shortcut and automatic startup.

QuickNote lives quietly in your **system tray** — left-click the tray icon to toggle the popup, or right-click for quick actions (**New Note**, **Open Notes Folder**, **Preferences…**, **Quit QuickNote**).

### Option B — Install from source (PowerShell)

Requires Python 3.10+ on Windows:

```powershell
git clone https://github.com/kenmiltonpanedatamog/QuickNote.git
cd QuickNote
.\windows\install.ps1
```

Pass `-NoStartup` if you don't want QuickNote to launch automatically when you sign in.

<details>
<summary><b>Build a standalone <code>QuickNote.exe</code> yourself</b></summary>

<br />

```powershell
python -m pip install -r windows\requirements-build.txt
.\windows\build.ps1
```

The single-file executable is written to `windows\dist\QuickNote.exe`.

</details>

> On Windows, settings are saved to `%APPDATA%\QuickNote\config.ini`, and notes default to `%USERPROFILE%\Documents\QuickNotes`.

---

## Customize

Click the **settings icon** in the top-right corner of QuickNote to change how it looks and behaves — no config editing required.

<div align="center">
  <img src="assets/preferences.png" alt="QuickNote Preferences window" width="540" />
</div>

<br />

| Option | What it does |
| --- | --- |
| **Notes Folder** | Choose where `.md` notes are saved using the text box or the native folder picker button |
| **Daily Note Mode** | Append timestamped bullets to `YYYY-MM-DD.md` by default (toggle on the fly with `Ctrl + D`) |
| **Filename Pattern** | Customize filenames in New File mode using `{date}`, `{time}`, `{timestamp}`, `{slug}`, etc. |
| **Note Template** | Optional template for New File mode (e.g. YAML frontmatter with `{datetime}`, `{title}`, `{content}`) |
| **Theme** | Pick from **Obsidian Dark**, **Light**, **Catppuccin Mocha**, or **System / Adwaita** |
| **Card Width** | Make the popup narrower or wider (`380px` – `900px`) |
| **Opacity** | Adjust how translucent or solid the card looks (`0.45` – `1.00`) |
| **Close on Blur** | Automatically close the popup when you click outside it |
| **Notifications** | Show a brief desktop notification when a note is saved |
| **Global Hotkey *(Windows)*** | Customize the system-wide shortcut (default `Ctrl+Space`, validated live) |
| **Start with Windows *(Windows)*** | Launch QuickNote silently in the system tray when you sign in |

> Prefer editing a file? Your settings are saved in `~/.config/quicknote/config.ini` on Linux and `%APPDATA%\QuickNote\config.ini` on Windows.

---

## Uninstall

**Linux**
```bash
./uninstall.sh
```

**Windows (PowerShell)**
```powershell
.\windows\uninstall.ps1
```
Pass `-RemoveConfig` to also delete `%APPDATA%\QuickNote\config.ini`.

This removes the app, shortcut, and background service. **Your saved notes are never deleted.**

---

## License

MIT License
