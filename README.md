<div align="center">

<img src="assets/quicknote.svg" alt="QuickNote Icon" width="84" />

# QuickNote

**Capture Markdown notes in a second — from anywhere on Linux.**

![Platform](https://img.shields.io/badge/Linux-Wayland%20%26%20X11-8a5cf5?style=flat-square&logo=linux&logoColor=white)
![Theme](https://img.shields.io/badge/Theme-Obsidian%20Dark-26262c?style=flat-square)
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
2. Type your note and press **`Enter`** to save it as a `.md` file.
3. Press **`Esc`** (or click outside) to close without saving.

Every note is saved with the date and a short title — like `2026-12-22_143015_weekend-hike-ideas.md` — so it drops neatly into your notes folder or directly into your **Obsidian** vault inbox.

---

## Highlights

- **Opens instantly** — Runs quietly in the background using very little memory, so the popup appears the moment you hit `Ctrl + Space`.
- **Obsidian-inspired design** — Clean dark charcoal card with soft violet accents that feels right at home next to Obsidian.
- **No clutter, no lock-in** — Saves plain Markdown files straight to any folder on your computer.
- **Easy to customize** — Adjust your notes folder, window width, transparency, and notifications right from the app.

---

## Install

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

## Customize

Click the **settings icon** in the top-right corner of QuickNote to change how it looks and behaves — no config editing required.

<div align="center">
  <img src="assets/preferences.png" alt="QuickNote Preferences window" width="540" />
</div>

<br />

| Option | What it does |
| --- | --- |
| **Notes Folder** | Choose where `.md` notes are saved (e.g. `~/Documents/QuickNotes` or your Obsidian inbox) |
| **Card Width** | Make the popup narrower or wider (`380px` – `900px`) |
| **Opacity** | Adjust how translucent or solid the card looks (`0.45` – `1.00`) |
| **Close on Blur** | Automatically close the popup when you click outside it |
| **Notifications** | Show a brief desktop notification when a note is saved |

> Prefer editing a file? Your settings are saved in `~/.config/quicknote/config.ini`.

---

## Uninstall

```bash
./uninstall.sh
```

This removes the app, shortcut, and background service. **Your saved notes are never deleted.**

---

## License

MIT License
