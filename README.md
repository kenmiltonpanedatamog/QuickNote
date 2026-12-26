<div align="center">

<img src="assets/quicknote.svg" alt="QuickNote Icon" width="84" />

# QuickNote

**Capture Markdown notes in a second — from anywhere on Linux or Windows.**

![Platform Linux](https://img.shields.io/badge/Linux-Wayland%20%26%20X11-8a5cf5?style=flat-square&logo=linux&logoColor=white)
![Platform Windows](https://img.shields.io/badge/Windows-10%20%26%2011-0078d4?style=flat-square&logo=windows&logoColor=white)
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
2. Type a quick thought (press **`Shift + Enter`** for newlines, or **`Ctrl + V`** to paste text or clipboard images as Markdown links) and press **`Enter`** to save.
3. Press **`Esc`** (or click outside) to close without saving.

By default, notes are appended as timestamped bullets (`- 14:30 ...`) to today's daily note — like `2026-12-25.md` — ready for **Obsidian Daily Notes**. Press **`Ctrl + D`** (or click the **DAILY** badge) anytime to save a note as its own `.md` file instead. *(The bottom bar also shows `Ctrl + S` reserved for a future feature.)*

---

## Highlights

- **Cross-platform** — Runs smoothly on **Linux** (Wayland & X11 background daemon) and **Windows 10/11** (system tray app with native global hotkey and launch at sign-in).
- **Opens instantly** — Runs quietly in the background using very little memory, so the popup appears the moment you hit `Ctrl + Space`.
- **Daily Notes or individual files** — Appends timestamped bullets to `YYYY-MM-DD.md` by default, or switch to **New File** mode with `Ctrl + D` using custom filename patterns and templates.
- **Multi-line ready** — Starts as a sleek single line and grows smoothly as you press `Shift + Enter` for lists, links, or pasted notes.
- **Clipboard image paste (source mode)** *(Linux)* — Press `Ctrl + V` with an image in your clipboard to insert plain Markdown links (no preview). Inside Obsidian vaults it respects `.obsidian/app.json` (`attachments/` + `![[...]]`), and images are only written to disk when you save.
- **Realtime typewriter sounds** *(Linux, optional)* — Choose from 4 real recorded vintage typewriter packs (**1960s Mechanical**, **Olivetti Lettera 22**, **IBM Selectric II**, **Daisy Wheel**) with volume control, soft-knee clipping limiter, platen line-feed on `Shift + Enter`, analog return bell on `Enter`, and an optional 65-character margin bell.
- **Analog typing feel** *(Linux)* — Switch on a monospace typewriter font (`Courier Prime` / `IBM Plex Mono` / `Nimbus Mono PS`), customize your welcome text, and view a live `Ln · words · lines` readout beside your save path.
- **Five built-in themes** — Switch between **Obsidian Dark**, **Light**, **Paper Cream**, **Catppuccin Mocha**, and **System / Adwaita** right from Settings *(four on Windows)*.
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

Click the **settings icon** in the top-right corner of QuickNote to change how it looks and behaves — no config editing required. On Linux, **Settings** opens as a unified translucent panel matching your active theme and opacity, displays the app version, and stays open when you click **Save & Apply** (`Saved ✓`).

<div align="center">
  <img src="assets/preferences.png" alt="QuickNote Preferences window" width="540" />
</div>

<br />

| Option | What it does |
| --- | --- |
| **Notes folder** | Choose where `.md` notes and attachments are saved using the text box or **Browse** |
| **Daily note mode** | Append timestamped bullets to `YYYY-MM-DD.md` by default (toggle on the fly with `Ctrl + D`) |
| **Filename pattern** | Customize filenames in New File mode using `{date}`, `{time}`, `{timestamp}`, `{slug}`, etc., with **Undo** to restore the default |
| **Note template** | Optional template for New File mode (e.g. YAML frontmatter with `{datetime}`, `{title}`, `{content}`), with **Undo** to clear |
| **Welcome text *(Linux)*** | Customize the placeholder words shown in an empty note box, with **Undo** to restore `"Write a note…"` |
| **Typewriter font *(Linux)*** | Use a monospace typewriter font (`Courier Prime` / `IBM Plex Mono` / `Nimbus Mono PS`) |
| **Current line & counts *(Linux)*** | Show live `Ln · words · lines` at the top right (on by default) |
| **Theme** | Pick from **Obsidian Dark**, **Light**, **Paper Cream** *(Linux)*, **Catppuccin Mocha**, or **System / Adwaita** |
| **Width & opacity** | Adjust card width (`380px` – `900px`) and translucency (`0.45` – `1.00`) |
| **Close on blur & notify** | Dismiss when clicking outside, and show a desktop notification when a note is saved |
| **Typewriter sounds *(Linux)*** | Optional realtime recorded audio with **Sound Pack** switcher (4 packs), **Volume** slider (`0%` – `100%`), soft-knee **Limiter**, and 65-character **Line bell** |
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
