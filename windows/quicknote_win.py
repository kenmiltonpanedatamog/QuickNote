#!/usr/bin/env python3
"""QuickNote for Windows — PySide6 (Qt6) floating note-capture popup.

Press Ctrl+Space (or your configured hotkey) from anywhere, type a Markdown
note, and press Enter to save. Runs quietly in the Windows system tray for
instant activation.
"""

from __future__ import annotations

import datetime as dt
import os
import sys
from pathlib import Path

# Ensure sibling imports work when invoked from any working directory.
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from core import (  # noqa: E402
    APP_ID,
    APP_NAME,
    CARD_MARGIN,
    DEFAULT_FILENAME_PATTERN,
    DEFAULT_HOTKEY,
    DEFAULT_THEME,
    MAX_OPACITY,
    MAX_WIDTH,
    MIN_OPACITY,
    MIN_WIDTH,
    THEMES,
    VERSION,
    Config,
    _debug,
    _display_path,
    _escape_template,
    _resolve_notes_dir,
    _unescape_template,
    append_daily_note,
    build_qss,
    default_config_path,
    format_hotkey,
    ipc_server_name,
    load_config,
    parse_hotkey,
    save_config_file,
    save_note,
)
from win32_integration import (  # noqa: E402
    IS_WINDOWS,
    Win32HotkeyController,
    force_foreground,
    get_start_with_windows,
    set_app_user_model_id,
    set_start_with_windows,
)

# Help PyInstaller discover SVG image support cleanly.
try:
    import PySide6.QtSvg  # noqa: F401
except Exception:
    pass

from PySide6.QtCore import QEvent, QPoint, QSize, Qt, QTimer, QUrl, Signal  # noqa: E402
from PySide6.QtGui import (  # noqa: E402
    QAction,
    QColor,
    QCursor,
    QDesktopServices,
    QGuiApplication,
    QIcon,
    QKeyEvent,
    QPixmap,
)
from PySide6.QtNetwork import QLocalServer, QLocalSocket  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QStyle,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)


def _find_asset(*relative_names: str) -> Path | None:
    """Locate bundled or repo assets across PyInstaller MEIPASS, windows/, and ../assets/."""
    roots: list[Path] = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        roots.append(Path(meipass))
    roots.append(_HERE)
    roots.append(_HERE.parent)
    roots.append(_HERE / "assets")
    roots.append(_HERE.parent / "assets")

    for root in roots:
        for rel in relative_names:
            candidate = root / rel
            try:
                if candidate.is_file():
                    return candidate
            except OSError:
                continue
    return None


def _load_app_icon() -> QIcon:
    ico = _find_asset("quicknote.ico")
    if ico is not None:
        icon = QIcon(str(ico))
        if not icon.isNull():
            return icon
    svg = _find_asset("assets/quicknote.svg", "quicknote.svg")
    if svg is not None:
        icon = QIcon(str(svg))
        if not icon.isNull():
            return icon
    return QApplication.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogDetailedView)


def _load_logo_pixmap(size: int = 22) -> QPixmap:
    svg = _find_asset("assets/quicknote.svg", "quicknote.svg")
    if svg is not None:
        pm = QIcon(str(svg)).pixmap(QSize(size, size))
        if not pm.isNull():
            return pm
    ico = _find_asset("quicknote.ico")
    if ico is not None:
        pm = QIcon(str(ico)).pixmap(QSize(size, size))
        if not pm.isNull():
            return pm
    return QPixmap()


def _repolish(widget: QWidget | None) -> None:
    if widget is None:
        return
    style = widget.style()
    if style is not None:
        style.unpolish(widget)
        style.polish(widget)
    widget.update()


def _make_shadow(parent: QWidget, blur: int = 28, dy: int = 8, alpha: int = 140) -> QGraphicsDropShadowEffect:
    effect = QGraphicsDropShadowEffect(parent)
    effect.setBlurRadius(blur)
    effect.setOffset(0, dy)
    effect.setColor(QColor(0, 0, 0, alpha))
    return effect


def _try_send_ipc_command(server_name: str, command: str) -> bool:
    socket = QLocalSocket()
    socket.connectToServer(server_name)
    if not socket.waitForConnected(250):
        return False
    try:
        socket.write((command + "\n").encode("utf-8"))
        socket.flush()
        socket.waitForBytesWritten(250)
        if socket.waitForReadyRead(400):
            ack = bytes(socket.readAll())
            return ack.startswith(b"OK")
        return False
    finally:
        socket.disconnectFromServer()
        socket.close()


def _safe_print(text: str) -> None:
    if sys.stdout is None:
        return
    try:
        print(text, flush=True)
    except OSError:
        pass


# ---------------------------------------------------------------------------
# Auto-growing multi-line note input
# ---------------------------------------------------------------------------

class AutoGrowTextEdit(QPlainTextEdit):
    submitRequested = Signal()
    cancelRequested = Signal()
    toggleDailyRequested = Signal()
    prefsRequested = Signal()

    MIN_HEIGHT = 32
    MAX_HEIGHT = 168

    def __init__(self, field_frame: QFrame | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._field_frame = field_frame
        self._im_preedit_active = False
        self.setObjectName("qnEntry")
        self.setPlaceholderText("Write a note…")
        self.setTabChangesFocus(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setToolTip("Enter to save, Shift+Enter for newline, Escape to cancel")
        self.document().setDocumentMargin(2)
        self.textChanged.connect(self._adjust_height)
        self.setFixedHeight(self.MIN_HEIGHT)

    def set_field_frame(self, field_frame: QFrame) -> None:
        self._field_frame = field_frame

    def inputMethodEvent(self, event) -> None:
        self._im_preedit_active = bool(event.preeditString())
        super().inputMethodEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if self._im_preedit_active:
            super().keyPressEvent(event)
            return

        key = event.key()
        mods = event.modifiers()

        if key == Qt.Key.Key_Escape:
            self.cancelRequested.emit()
            event.accept()
            return

        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if mods & Qt.KeyboardModifier.ShiftModifier:
                super().keyPressEvent(event)
            else:
                self.submitRequested.emit()
                event.accept()
            return

        ctrl_only = (
            bool(mods & Qt.KeyboardModifier.ControlModifier)
            and not bool(mods & Qt.KeyboardModifier.AltModifier)
            and not bool(mods & Qt.KeyboardModifier.MetaModifier)
        )
        if ctrl_only and key == Qt.Key.Key_D:
            self.toggleDailyRequested.emit()
            event.accept()
            return
        if ctrl_only and key == Qt.Key.Key_Comma:
            self.prefsRequested.emit()
            event.accept()
            return

        super().keyPressEvent(event)

    def focusInEvent(self, event) -> None:
        super().focusInEvent(event)
        if self._field_frame is not None:
            self._field_frame.setProperty("focused", "true")
            _repolish(self._field_frame)

    def focusOutEvent(self, event) -> None:
        super().focusOutEvent(event)
        if self._field_frame is not None:
            self._field_frame.setProperty("focused", "false")
            _repolish(self._field_frame)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._adjust_height()

    def _adjust_height(self) -> None:
        doc = self.document()
        layout = doc.documentLayout()
        # Use bounding rect height when available; fall back to block count estimate.
        if layout is not None:
            viewport_width = max(120, self.viewport().width())
            doc.setTextWidth(viewport_width)
            rect = layout.documentSize()
            line_height = self.fontMetrics().lineSpacing()
            raw_h = int(rect.height()) + 8
            if not self.toPlainText():
                raw_h = max(self.MIN_HEIGHT, min(raw_h, line_height + 12))
        else:
            raw_h = self.MIN_HEIGHT

        target_h = max(self.MIN_HEIGHT, min(self.MAX_HEIGHT, raw_h))
        if target_h != self.height():
            self.setFixedHeight(target_h)
            win = self.window()
            if win is not None and win.isVisible():
                win.adjustSize()


# ---------------------------------------------------------------------------
# Preferences dialog
# ---------------------------------------------------------------------------

class PreferencesDialog(QDialog):
    def __init__(self, controller: QuickNoteController, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self._drag_offset: QPoint | None = None
        self._theme_keys = list(THEMES.keys())

        self.setWindowTitle("QuickNote Preferences")
        self.setWindowFlags(
            Qt.WindowType.Dialog
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setModal(True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(CARD_MARGIN, CARD_MARGIN, CARD_MARGIN, CARD_MARGIN)

        card = QFrame(self)
        card.setObjectName("qnPrefsCard")
        card.setMinimumWidth(480)
        card.setGraphicsEffect(_make_shadow(card, blur=28, dy=8, alpha=145))
        outer.addWidget(card)
        self._card = card

        root = QVBoxLayout(card)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        # Draggable header
        header = QWidget(card)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(10)
        logo = QLabel(header)
        pm = _load_logo_pixmap(20)
        if not pm.isNull():
            logo.setPixmap(pm)
        title = QLabel("QuickNote Preferences", header)
        title.setObjectName("qnTitle")
        header_layout.addWidget(logo)
        header_layout.addWidget(title)
        header_layout.addStretch(1)
        root.addWidget(header)
        self._header = header
        header.installEventFilter(self)

        cfg = controller.config
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(11)

        def _row_label(text: str) -> QLabel:
            lbl = QLabel(text, card)
            lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            return lbl

        # 0. Notes Folder
        dir_row = QHBoxLayout()
        dir_row.setContentsMargins(0, 0, 0, 0)
        dir_row.setSpacing(6)
        self.entry_dir = QLineEdit(_display_path(cfg.notes_dir), card)
        btn_browse = QPushButton("Browse…", card)
        btn_browse.clicked.connect(self._on_browse_clicked)
        dir_row.addWidget(self.entry_dir, 1)
        dir_row.addWidget(btn_browse)
        grid.addWidget(_row_label("Notes Folder:"), 0, 0)
        grid.addLayout(dir_row, 0, 1)

        # 1. Daily Note Mode
        self.chk_daily = QCheckBox("Append timestamped bullets to YYYY-MM-DD.md", card)
        self.chk_daily.setChecked(cfg.daily_note)
        grid.addWidget(_row_label("Daily Note Mode:"), 1, 0)
        grid.addWidget(self.chk_daily, 1, 1)

        # 2. Filename Pattern
        self.entry_pattern = QLineEdit(cfg.filename_pattern, card)
        self.entry_pattern.setPlaceholderText(DEFAULT_FILENAME_PATTERN)
        self.entry_pattern.setToolTip(
            "Used in New File mode (Ctrl+D to switch). "
            "Tokens: {date}, {time}, {timestamp}, {slug}, {year}, {month}, {day}, {hour}, {minute}, {second}"
        )
        grid.addWidget(_row_label("Filename Pattern:"), 2, 0)
        grid.addWidget(self.entry_pattern, 2, 1)

        # 3. Note Template
        self.entry_template = QLineEdit(_escape_template(cfg.note_template), card)
        self.entry_template.setPlaceholderText(r"---\ncreated: {datetime}\n---\n\n{content}")
        self.entry_template.setToolTip(
            "Used in New File mode (Ctrl+D to switch). "
            "Tokens: {content}, {text}, {title}, {date}, {time}, {datetime}, {timestamp}. "
            "Use \\n for newlines (leave empty for raw text)."
        )
        grid.addWidget(_row_label("Note Template:"), 3, 0)
        grid.addWidget(self.entry_template, 3, 1)

        # 4. Global Hotkey
        self.entry_hotkey = QLineEdit(cfg.hotkey, card)
        self.entry_hotkey.setPlaceholderText(DEFAULT_HOTKEY)
        self.entry_hotkey.setToolTip("Examples: Ctrl+Space, Ctrl+Alt+N, Win+Shift+Q")
        self.entry_hotkey.textChanged.connect(self._validate_hotkey_live)
        grid.addWidget(_row_label("Global Hotkey:"), 4, 0)
        grid.addWidget(self.entry_hotkey, 4, 1)

        # 5. Theme
        self.combo_theme = QComboBox(card)
        for key in self._theme_keys:
            self.combo_theme.addItem(THEMES[key]["label"], key)
        active_theme = cfg.theme if cfg.theme in THEMES else DEFAULT_THEME
        self.combo_theme.setCurrentIndex(self._theme_keys.index(active_theme))
        grid.addWidget(_row_label("Theme:"), 5, 0)
        grid.addWidget(self.combo_theme, 5, 1)

        # 6. Card Width
        self.spin_width = QSpinBox(card)
        self.spin_width.setRange(MIN_WIDTH, MAX_WIDTH)
        self.spin_width.setSingleStep(10)
        self.spin_width.setValue(cfg.width)
        self.spin_width.setSuffix(" px")
        grid.addWidget(_row_label("Card Width:"), 6, 0)
        grid.addWidget(self.spin_width, 6, 1)

        # 7. Opacity
        self.spin_opacity = QDoubleSpinBox(card)
        self.spin_opacity.setRange(MIN_OPACITY, MAX_OPACITY)
        self.spin_opacity.setSingleStep(0.05)
        self.spin_opacity.setDecimals(2)
        self.spin_opacity.setValue(cfg.opacity)
        grid.addWidget(_row_label("Opacity:"), 7, 0)
        grid.addWidget(self.spin_opacity, 7, 1)

        # 8. Close on Blur
        self.chk_blur = QCheckBox("Automatically hide when clicking outside", card)
        self.chk_blur.setChecked(cfg.close_on_blur)
        grid.addWidget(_row_label("Close on Blur:"), 8, 0)
        grid.addWidget(self.chk_blur, 8, 1)

        # 9. Notifications
        self.chk_notify = QCheckBox("Show tray notification after saving", card)
        self.chk_notify.setChecked(cfg.notify)
        grid.addWidget(_row_label("Notifications:"), 9, 0)
        grid.addWidget(self.chk_notify, 9, 1)

        # 10. Start with Windows
        self.chk_startup = QCheckBox("Launch silently in system tray at sign-in", card)
        startup_checked = get_start_with_windows() if IS_WINDOWS else cfg.start_with_windows
        self.chk_startup.setChecked(startup_checked)
        grid.addWidget(_row_label("Start with Windows:"), 10, 0)
        grid.addWidget(self.chk_startup, 10, 1)

        grid.setColumnStretch(1, 1)
        root.addLayout(grid)

        # Inline validation / registration feedback
        self.status_label = QLabel(card)
        self.status_label.setObjectName("qnStatus")
        self.status_label.setWordWrap(True)
        self.status_label.setVisible(False)
        root.addWidget(self.status_label)

        # Footer
        footer = QHBoxLayout()
        footer.setContentsMargins(0, 2, 0, 0)
        footer.setSpacing(8)
        esc_key = QLabel("Esc", card)
        esc_key.setObjectName("qnKey")
        esc_txt = QLabel("close", card)
        esc_txt.setObjectName("qnHint")
        btn_cancel = QPushButton("Cancel", card)
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("Save & Apply", card)
        btn_save.setObjectName("qnPrimaryBtn")
        btn_save.clicked.connect(self._on_save_clicked)

        footer.addWidget(esc_key)
        footer.addWidget(esc_txt)
        footer.addStretch(1)
        footer.addWidget(btn_cancel)
        footer.addWidget(btn_save)
        root.addLayout(footer)

    def _set_status(self, message: str, kind: str = "error") -> None:
        if not message:
            self.status_label.setVisible(False)
            self.status_label.setText("")
            return
        self.status_label.setText(message)
        self.status_label.setProperty("kind", kind)
        _repolish(self.status_label)
        self.status_label.setVisible(True)
        self.adjustSize()

    def _validate_hotkey_live(self, text: str) -> None:
        raw = text.strip()
        if not raw:
            self._set_status("Enter a global hotkey (e.g. Ctrl+Space).", "hint")
            return
        try:
            parse_hotkey(raw)
        except ValueError as exc:
            self._set_status(str(exc), "error")
            return
        self._set_status("")

    def eventFilter(self, watched, event) -> bool:
        if watched is self._header:
            etype = event.type()
            if etype == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                return True
            if etype == QEvent.Type.MouseMove and self._drag_offset is not None:
                self.move(event.globalPosition().toPoint() - self._drag_offset)
                return True
            if etype == QEvent.Type.MouseButtonRelease:
                self._drag_offset = None
                return True
        return super().eventFilter(watched, event)

    def _on_browse_clicked(self) -> None:
        try:
            start_dir = str(_resolve_notes_dir(self.entry_dir.text()))
        except Exception:
            start_dir = str(self.controller.config.notes_dir)
        selected = QFileDialog.getExistingDirectory(self, "Choose Notes Folder", start_dir)
        if selected:
            self.entry_dir.setText(_display_path(Path(selected)))

    def _on_save_clicked(self) -> None:
        raw_dir = self.entry_dir.text().strip()
        try:
            resolved_dir = _resolve_notes_dir(raw_dir)
        except Exception:
            resolved_dir = self.controller.config.notes_dir

        raw_hotkey = self.entry_hotkey.text().strip() or DEFAULT_HOTKEY
        try:
            canonical_hotkey = format_hotkey(raw_hotkey)
        except ValueError as exc:
            self._set_status(f"Invalid hotkey: {exc}", "error")
            self.entry_hotkey.setFocus()
            return

        theme_idx = self.combo_theme.currentIndex()
        theme = (
            self._theme_keys[theme_idx]
            if 0 <= theme_idx < len(self._theme_keys)
            else DEFAULT_THEME
        )
        raw_pattern = self.entry_pattern.text().strip() or DEFAULT_FILENAME_PATTERN
        raw_template = self.entry_template.text()
        note_template = _unescape_template(raw_template) if raw_template.strip() else ""
        start_with_win = self.chk_startup.isChecked()

        # Attempt hotkey registration before committing when running on Windows in resident mode.
        hotkey_warning = ""
        if self.controller.resident and IS_WINDOWS:
            if canonical_hotkey != self.controller.config.hotkey or not self.controller.hotkey.registered:
                ok, err = self.controller.hotkey.register(canonical_hotkey)
                if not ok:
                    self._set_status(err, "error")
                    self.entry_hotkey.setFocus()
                    return
        elif IS_WINDOWS and not self.controller.resident:
            hotkey_warning = ""

        if IS_WINDOWS:
            if not set_start_with_windows(start_with_win):
                hotkey_warning = "Could not update Windows Startup registry entry."

        new_config = Config(
            notes_dir=resolved_dir,
            width=int(self.spin_width.value()),
            opacity=float(self.spin_opacity.value()),
            close_on_blur=self.chk_blur.isChecked(),
            notify=self.chk_notify.isChecked(),
            source=self.controller.config.source,
            theme=theme,
            daily_note=self.chk_daily.isChecked(),
            filename_pattern=raw_pattern,
            note_template=note_template,
            hotkey=canonical_hotkey,
            start_with_windows=start_with_win,
        )

        save_config_file(new_config, raw_notes_dir_str=raw_dir or str(resolved_dir))
        self.controller.apply_config(new_config)
        if hotkey_warning:
            _debug(hotkey_warning)
        self.accept()


# ---------------------------------------------------------------------------
# Main floating popup window
# ---------------------------------------------------------------------------

class QuickNoteWindow(QWidget):
    def __init__(self, controller: QuickNoteController) -> None:
        super().__init__()
        self.controller = controller
        self._daily_mode = controller.config.daily_note
        self._saving = False
        self._was_active = False

        self.setWindowTitle(APP_NAME)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(CARD_MARGIN, CARD_MARGIN, CARD_MARGIN, CARD_MARGIN)
        self.setObjectName("qnOuter")

        card = QFrame(self)
        card.setObjectName("qnCard")
        card.setFixedWidth(controller.config.width)
        card.setGraphicsEffect(_make_shadow(card, blur=30, dy=10, alpha=145))
        outer.addWidget(card)
        self.card = card

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 14, 18, 12)
        card_layout.setSpacing(10)

        # Header
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(9)

        logo = QLabel(card)
        pm = _load_logo_pixmap(22)
        if not pm.isNull():
            logo.setPixmap(pm)
            logo.setFixedSize(22, 22)

        title = QLabel(APP_NAME, card)
        title.setObjectName("qnTitle")

        badge = QPushButton(card)
        badge.setObjectName("qnBadge")
        badge.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        badge.setCursor(Qt.CursorShape.PointingHandCursor)
        badge.clicked.connect(self.toggle_daily_mode)
        self.badge_btn = badge

        btn_settings = QPushButton("⚙", card)
        btn_settings.setObjectName("qnIconBtn")
        btn_settings.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn_settings.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_settings.setToolTip("Preferences & Settings (Ctrl+,)")
        btn_settings.clicked.connect(self.controller.open_preferences)

        header.addWidget(logo)
        header.addWidget(title)
        header.addStretch(1)
        header.addWidget(badge)
        header.addWidget(btn_settings)
        card_layout.addLayout(header)

        # Input field
        field = QFrame(card)
        field.setObjectName("qnField")
        field.setProperty("focused", "false")
        field.setProperty("error", "false")
        field_layout = QHBoxLayout(field)
        field_layout.setContentsMargins(12, 8, 12, 8)
        field_layout.setSpacing(8)
        self.field = field

        entry = AutoGrowTextEdit(field_frame=field, parent=field)
        entry.submitRequested.connect(self._on_submit)
        entry.cancelRequested.connect(self.dismiss)
        entry.toggleDailyRequested.connect(self.toggle_daily_mode)
        entry.prefsRequested.connect(self.controller.open_preferences)
        entry.textChanged.connect(self._on_text_changed)
        field_layout.addWidget(entry)
        self.entry = entry
        card_layout.addWidget(field)

        # Status / error banner
        status = QLabel(card)
        status.setObjectName("qnStatus")
        status.setWordWrap(True)
        status.setVisible(False)
        self.status_label = status
        card_layout.addWidget(status)

        # Footer
        footer = QHBoxLayout()
        footer.setContentsMargins(0, 0, 0, 0)
        footer.setSpacing(8)

        folder_icon = QLabel("📁", card)
        folder_icon.setObjectName("qnFolderIcon")

        path_label = QLabel(card)
        path_label.setObjectName("qnPath")
        path_label.setMinimumWidth(80)
        self.path_label = path_label

        footer.addWidget(folder_icon)
        footer.addWidget(path_label, 1)

        def _add_hint(key_text: str, action_text: str) -> None:
            pair = QHBoxLayout()
            pair.setSpacing(4)
            pair.setContentsMargins(0, 0, 0, 0)
            k = QLabel(key_text, card)
            k.setObjectName("qnKey")
            t = QLabel(action_text, card)
            t.setObjectName("qnHint")
            pair.addWidget(k)
            pair.addWidget(t)
            footer.addLayout(pair)

        _add_hint("Enter", "save")
        _add_hint("Shift+Enter", "newline")
        _add_hint("Esc", "cancel")
        card_layout.addLayout(footer)

        self.apply_config(controller.config)

    def apply_config(self, config: Config) -> None:
        self._daily_mode = config.daily_note
        self.card.setFixedWidth(config.width)
        self._update_path_label(config.notes_dir)
        self._update_mode_badge()
        self.adjustSize()

    def _update_path_label(self, notes_dir: Path) -> None:
        full_display = _display_path(notes_dir)
        fm = self.path_label.fontMetrics()
        max_px = max(120, self.card.width() - 250)
        elided = fm.elidedText(full_display, Qt.TextElideMode.ElideMiddle, max_px)
        self.path_label.setText(elided)
        self.path_label.setToolTip(str(notes_dir))

    def _update_mode_badge(self) -> None:
        if self._daily_mode:
            today = dt.date.today().strftime("%Y-%m-%d")
            self.badge_btn.setText("DAILY")
            self.badge_btn.setProperty("mode", "daily")
            self.badge_btn.setToolTip(f"Appending to {today}.md (Ctrl+D to toggle)")
        else:
            self.badge_btn.setText("NEW FILE")
            self.badge_btn.setProperty("mode", "new-file")
            self.badge_btn.setToolTip("Saving as a new .md file (Ctrl+D to toggle)")
        _repolish(self.badge_btn)

    def toggle_daily_mode(self) -> None:
        self._daily_mode = not self._daily_mode
        self._update_mode_badge()
        self.entry.setFocus()
        _debug(f"daily mode toggled -> {self._daily_mode}")

    def set_status(self, message: str, kind: str = "") -> None:
        if not message:
            self.status_label.setVisible(False)
            self.status_label.setText("")
            self.field.setProperty("error", "false")
            _repolish(self.field)
            self.adjustSize()
            return
        self.status_label.setText(message)
        self.status_label.setProperty("kind", kind)
        _repolish(self.status_label)
        self.status_label.setVisible(True)
        self.field.setProperty("error", "true" if kind == "error" else "false")
        _repolish(self.field)
        self.adjustSize()

    def _on_text_changed(self) -> None:
        if self.status_label.isVisible():
            self.set_status("")

    def position_on_active_screen(self) -> None:
        self.adjustSize()
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        if screen is None:
            return
        geo = screen.availableGeometry()
        x = geo.x() + (geo.width() - self.width()) // 2
        y = geo.y() + int((geo.height() - self.height()) * 0.28)
        self.move(max(geo.x(), x), max(geo.y(), y))

    def show_popup(self) -> None:
        if not self.isVisible():
            self._saving = False
            self._was_active = False
            self._daily_mode = self.controller.config.daily_note
            self._update_mode_badge()
            self.set_status("")
            self.entry.clear()
            self.entry.setFixedHeight(AutoGrowTextEdit.MIN_HEIGHT)
        self.position_on_active_screen()
        self.show()
        self.raise_()
        self.activateWindow()
        self.entry.setFocus()
        force_foreground(int(self.winId()))

    def dismiss(self) -> None:
        self._was_active = False
        self._saving = False
        self.set_status("")
        self.entry.clear()
        self.hide()
        if not self.controller.resident:
            self.controller.quit()

    def _on_submit(self) -> None:
        if self._saving:
            return
        text = self.entry.toPlainText()
        if not text.strip():
            self.set_status("Type a note first.", "hint")
            return

        self._saving = True
        cfg = self.controller.config
        try:
            if self._daily_mode:
                saved_path = append_daily_note(cfg.notes_dir, text)
            else:
                saved_path = save_note(
                    cfg.notes_dir,
                    text,
                    filename_pattern=cfg.filename_pattern,
                    note_template=cfg.note_template,
                    unescape_template=False,
                )
        except Exception as exc:
            self._saving = False
            reason = getattr(exc, "strerror", None) or str(exc)
            self.set_status(
                f"Couldn't save note: {reason}. Check {_display_path(cfg.notes_dir)}.",
                "error",
            )
            _debug(f"save failed: {exc!r}")
            return

        _debug(f"saved note: {saved_path}")
        self.dismiss()
        if cfg.notify:
            self.controller.notify_saved(saved_path)

    def changeEvent(self, event) -> None:
        if event.type() == QEvent.Type.ActivationChange:
            active = self.isActiveWindow()
            _debug(f"isActiveWindow -> {active} (prefs_open={self.controller.prefs_open})")
            if active:
                self._was_active = True
            elif (
                self._was_active
                and self.controller.config.close_on_blur
                and not self._saving
                and not self.controller.prefs_open
                and self.isVisible()
            ):
                _debug("hiding after focus loss")
                self.dismiss()
        super().changeEvent(event)

    def closeEvent(self, event) -> None:
        if self.controller.resident:
            event.ignore()
            self.dismiss()
        else:
            event.accept()


# ---------------------------------------------------------------------------
# Application controller (tray, hotkey, IPC, lifecycle)
# ---------------------------------------------------------------------------

class QuickNoteController:
    def __init__(self, app: QApplication, config: Config, resident: bool) -> None:
        self.app = app
        self.config = config
        self.resident = resident
        self.prefs_open = False
        self._config_stat = self._stat_config()
        self._icon = _load_app_icon()
        self.app.setWindowIcon(self._icon)
        self.app.setQuitOnLastWindowClosed(not resident)

        self.hotkey = Win32HotkeyController(app, self.toggle_popup)
        self._ipc_server: QLocalServer | None = None
        self._tray: QSystemTrayIcon | None = None
        self._action_new: QAction | None = None
        self._prefs_dialog: PreferencesDialog | None = None

        self.app.setStyleSheet(build_qss(config))
        self.window = QuickNoteWindow(self)

        if self.resident:
            self._start_ipc_server()
            self._setup_tray()
            ok, err = self.hotkey.register(config.hotkey)
            if not ok and IS_WINDOWS and self._tray is not None:
                self._tray.showMessage(
                    APP_NAME,
                    f"{err} Open Preferences to pick another hotkey.",
                    QSystemTrayIcon.MessageIcon.Warning,
                    4500,
                )

    def _stat_config(self) -> tuple[int, int] | None:
        src = self.config.source
        if src is None:
            return None
        try:
            st = os.stat(src)
            return (st.st_mtime_ns, st.st_size)
        except OSError:
            return None

    def _reload_config_if_changed(self) -> None:
        current_stat = self._stat_config()
        if current_stat == self._config_stat:
            return
        self._config_stat = current_stat
        reloaded = load_config(self.config.source)
        if reloaded != self.config:
            self.apply_config(reloaded, update_hotkey=True)

    def apply_config(self, new_config: Config, update_hotkey: bool = False) -> None:
        old_hotkey = self.config.hotkey
        self.config = new_config
        self._config_stat = self._stat_config()
        self.app.setStyleSheet(build_qss(new_config))
        self.window.apply_config(new_config)
        if self._action_new is not None:
            self._action_new.setText(f"New Note ({new_config.hotkey})")
        if self._tray is not None:
            self._tray.setToolTip(f"{APP_NAME} ({new_config.hotkey})")
        if update_hotkey and self.resident and IS_WINDOWS and new_config.hotkey != old_hotkey:
            self.hotkey.register(new_config.hotkey)

    def _start_ipc_server(self) -> None:
        name = ipc_server_name(self.config.source)
        QLocalServer.removeServer(name)
        server = QLocalServer(self.app)
        if server.listen(name):
            server.newConnection.connect(self._on_ipc_connection)
            self._ipc_server = server
            _debug(f"IPC server listening on {name}")
        else:
            _debug(f"could not start IPC server {name}: {server.errorString()}")

    def _on_ipc_connection(self) -> None:
        if self._ipc_server is None:
            return
        while self._ipc_server.hasPendingConnections():
            sock = self._ipc_server.nextPendingConnection()
            if sock is None:
                continue
            sock.waitForReadyRead(150)
            raw = bytes(sock.readAll()).decode("utf-8", "ignore").strip()
            sock.write(b"OK")
            sock.flush()
            sock.waitForBytesWritten(150)
            sock.disconnectFromServer()
            sock.close()

            if raw == "quit":
                _debug("received quit command via IPC")
                QTimer.singleShot(0, self.quit)
            elif raw.startswith("show"):
                QTimer.singleShot(0, self.show_popup)

    def _setup_tray(self) -> None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            _debug("system tray unavailable")
            return
        tray = QSystemTrayIcon(self._icon, self.app)
        tray.setToolTip(f"{APP_NAME} ({self.config.hotkey})")

        menu = QMenu()
        act_new = QAction(f"New Note ({self.config.hotkey})", menu)
        act_new.triggered.connect(self.show_popup)
        act_open = QAction("Open Notes Folder", menu)
        act_open.triggered.connect(self.open_notes_folder)
        act_prefs = QAction("Preferences…", menu)
        act_prefs.triggered.connect(self.open_preferences)
        act_quit = QAction("Quit QuickNote", menu)
        act_quit.triggered.connect(self.quit)

        menu.addAction(act_new)
        menu.addAction(act_open)
        menu.addAction(act_prefs)
        menu.addSeparator()
        menu.addAction(act_quit)

        tray.setContextMenu(menu)
        tray.activated.connect(self._on_tray_activated)
        tray.show()

        self._tray = tray
        self._action_new = act_new

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.toggle_popup()

    def show_popup(self) -> None:
        self._reload_config_if_changed()
        if self._prefs_dialog is not None and self._prefs_dialog.isVisible():
            self._prefs_dialog.raise_()
            self._prefs_dialog.activateWindow()
            return
        self.window.show_popup()

    def toggle_popup(self) -> None:
        if self._prefs_dialog is not None and self._prefs_dialog.isVisible():
            self._prefs_dialog.raise_()
            self._prefs_dialog.activateWindow()
            return
        if self.window.isVisible():
            self.window.dismiss()
        else:
            self.show_popup()

    def open_notes_folder(self) -> None:
        notes_dir = self.config.notes_dir
        try:
            notes_dir.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(notes_dir)))

    def open_preferences(self) -> None:
        if self._prefs_dialog is not None and self._prefs_dialog.isVisible():
            self._prefs_dialog.raise_()
            self._prefs_dialog.activateWindow()
            return
        self.prefs_open = True
        dlg = PreferencesDialog(self, parent=self.window if self.window.isVisible() else None)
        self._prefs_dialog = dlg
        try:
            dlg.exec()
        finally:
            self._prefs_dialog = None
            self.prefs_open = False
            if self.window.isVisible():
                self.window.raise_()
                self.window.activateWindow()
                self.window.entry.setFocus()
                force_foreground(int(self.window.winId()))

    def notify_saved(self, saved_path: Path) -> None:
        if self._tray is not None and self._tray.isVisible():
            self._tray.showMessage("Note saved", saved_path.name, self._icon, 2500)

    def quit(self) -> None:
        self.hotkey.cleanup()
        if self._ipc_server is not None:
            self._ipc_server.close()
            QLocalServer.removeServer(ipc_server_name(self.config.source))
            self._ipc_server = None
        if self._tray is not None:
            self._tray.hide()
            self._tray = None
        self.app.quit()


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    args = argv[1:]

    if "--version" in args or "-V" in args:
        _safe_print(f"{APP_NAME} {VERSION}")
        return 0

    if "--help" in args or "-h" in args:
        cfg_path = default_config_path()
        _safe_print(
            f"{APP_NAME} {VERSION} — quick Markdown note capture for Windows\n\n"
            "Usage: QuickNote.exe [--tray | --daemon] [--quit] [--no-daemon] [--version] [--help]\n\n"
            "Press Ctrl+Space (or your configured hotkey) to open the popup,\n"
            "type a note and press Enter to save (Shift+Enter for newline).\n"
            "Press Ctrl+D to toggle Daily Note vs New File mode. Escape cancels.\n"
            "Click the gear icon (or press Ctrl+,) to open Preferences.\n\n"
            "Options:\n"
            "  --tray, --daemon    Start quietly in the system tray for instant popup activation\n"
            "  --quit              Stop a running background QuickNote instance\n"
            "  --no-daemon, --once Open a standalone popup without tray or IPC\n\n"
            f"Config: {cfg_path}\n"
            f"Notes:  {_display_path(load_config(cfg_path).notes_dir)}"
        )
        return 0

    config = load_config()
    server_name = ipc_server_name(config.source)

    if "--quit" in args:
        stopped = _try_send_ipc_command(server_name, "quit")
        _debug(f"quit running instance -> {stopped}")
        return 0

    tray_mode = "--tray" in args or "--daemon" in args
    no_daemon = (
        "--no-daemon" in args
        or "--once" in args
        or os.environ.get("QUICKNOTE_NO_DAEMON") in {"1", "true", "yes"}
    )

    if not no_daemon:
        if _try_send_ipc_command(server_name, "show"):
            _debug("activated existing QuickNote instance via IPC")
            return 0

    set_app_user_model_id(APP_ID)

    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(VERSION)
    app.setOrganizationName("QuickNote")

    resident = not no_daemon
    controller = QuickNoteController(app, config, resident=resident)
    if not tray_mode:
        controller.show_popup()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
