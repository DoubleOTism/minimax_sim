"""
Window with the settings, shown by the builds made by pyside6-deploy before the app starts.

The settings are saved in the profile of the user and passed to the app as environment variables,
config.py then reads them the same way as with scripts/run.sh. A run from the source never shows the window.
The window shows at every start until "Do not show next time" is checked, Shift held at the start shows it again.
Wayland tells the state of the keys only to a window with the focus, so there a small window shows before Shift is read.

Outside of the core, session and gui layers, the app does not know about it.
config.py must not be imported here, it has to read the environment only after the launcher has set it.
"""

import os
import sys
from collections.abc import MutableMapping
from pathlib import Path
from types import ModuleType

from PySide6.QtCore import QEventLoop, QSettings, Qt, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QStyleFactory,
    QVBoxLayout,
    QWidget,
)

from minimax_sim import settings
from minimax_sim.gui import theme
from minimax_sim.settings import Setting
from minimax_sim.texts import LANGUAGES

# Key of the saved choice whether the window shows at the next start
SHOW_KEY = "show_launcher"

# Largest limit the spin boxes take, the largest number of a QSpinBox
MAX_LIMIT = 2**31 - 1

# Window icon, the same as of the app
ICON = Path(__file__).with_name("icon.svg")

# Longest wait for the focus of the small window on Wayland, in milliseconds
FOCUS_WAIT = 1000


# Settings file in the profile of the user, in AppData on Windows and in ~/.config on Linux
def user_store() -> QSettings:
    return QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope, "minimax_sim", "minimax_sim")


# Saved value of a setting as text, the default when nothing is saved, empty for no value
def saved(store: QSettings, setting: Setting) -> str:
    default = "" if setting.default is None else str(setting.default)
    return str(store.value(setting.env, default))


# Put the saved settings into the environment, a setting without a value is removed from it
def set_environment(store: QSettings, environ: MutableMapping[str, str]) -> None:
    for setting in settings.ALL:
        value = saved(store, setting)
        if value:
            environ[setting.env] = value
        else:
            environ.pop(setting.env, None)


# Texts in the saved language
def texts_of(store: QSettings) -> ModuleType:
    return LANGUAGES.get(saved(store, settings.LANG), LANGUAGES[settings.LANG.default])


# Whether Shift is held at the start
# On Wayland only a window with the focus learns the state of the keys, so it is read in a small window there
def shift_held(app: QApplication, text: str) -> bool:
    if app.platformName() == "wayland":
        return shift_in_window(app, text, FOCUS_WAIT)
    return _shift(app)


# Whether Shift is held right now, as far as Qt knows
def _shift(app: QApplication) -> bool:
    return bool(app.queryKeyboardModifiers() & Qt.KeyboardModifier.ShiftModifier)


# Show a small window with the text until it gets the focus, at most for wait milliseconds,
# and read Shift while the window is still open, closing it makes Qt forget the state of the keys
def shift_in_window(app: QApplication, text: str, wait: int) -> bool:
    window = QLabel(text)
    window.setWindowFlags(Qt.WindowType.FramelessWindowHint)
    window.setMargin(20)
    loop = QEventLoop()
    timer = QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(loop.quit)

    def focus_changed(focus) -> None:
        if focus is not None:
            loop.quit()

    app.focusWindowChanged.connect(focus_changed)
    window.show()
    if app.focusWindow() is None:
        timer.start(wait)
        loop.exec()
    app.processEvents()
    shift = _shift(app)
    timer.stop()
    app.focusWindowChanged.disconnect(focus_changed)
    window.close()
    return shift


# Show the window when it is on or Shift is held, then put the settings into the environment
# Returns False when the window was closed without starting the app
def launch(app: QApplication, store: QSettings) -> bool:
    app.setWindowIcon(QIcon(str(ICON)))
    if store.value(SHOW_KEY, True, type=bool) or shift_held(app, texts_of(store).LAUNCHER_STARTING):
        dialog = LauncherDialog(store, app)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return False
    set_environment(store, os.environ)
    return True


# The window itself, it shows the saved settings and saves them on start
# Its texts are in the saved language, a new language shows at the next start
class LauncherDialog(QDialog):
    def __init__(self, store: QSettings, app: QApplication) -> None:
        super().__init__()
        self._store = store
        self._texts = texts = texts_of(store)
        self.setWindowTitle(texts.LAUNCHER_TITLE)

        self.language = self._choice(settings.LANG, (texts.LAUNCHER_CS, texts.LAUNCHER_EN))
        self.theme = self._choice(
            settings.THEME, (texts.LAUNCHER_THEME_SYSTEM, texts.LAUNCHER_THEME_LIGHT, texts.LAUNCHER_THEME_DARK)
        )
        self.window_mode = self._choice(
            settings.WINDOW_MODE, (texts.LAUNCHER_WINDOW, texts.LAUNCHER_MAXIMIZED, texts.LAUNCHER_FULLSCREEN)
        )

        # Part of the screen in percent, saved as a fraction like in scripts/run.sh
        self.window_scale = QSpinBox()
        self.window_scale.setRange(10, 100)
        self.window_scale.setSuffix(" %")
        self.window_scale.setValue(round(float(saved(store, settings.WINDOW_SCALE)) * 100))
        self.window_scale.setToolTip(texts.LAUNCHER_WINDOW_SCALE_TIP)

        self.max_events = self._limit(settings.MAX_EVENTS, texts.LAUNCHER_MAX_EVENTS_TIP)
        self.max_drawn_nodes = self._limit(settings.MAX_DRAWN_NODES, texts.LAUNCHER_MAX_DRAWN_NODES_TIP)

        self.presets = QLineEdit(saved(store, settings.PRESETS_FILE))
        self.presets.setPlaceholderText(texts.LAUNCHER_PRESETS_NONE)
        self.presets.setClearButtonEnabled(True)
        choose = QPushButton(texts.LAUNCHER_PRESETS_CHOOSE)
        choose.clicked.connect(self._choose_presets)
        presets_row = QHBoxLayout()
        presets_row.addWidget(self.presets, 1)
        presets_row.addWidget(choose)

        form = QFormLayout()
        form.addRow(texts.LAUNCHER_LANGUAGE, self.language)
        form.addRow(texts.LAUNCHER_THEME, self.theme)
        form.addRow(texts.LAUNCHER_WINDOW_MODE, self.window_mode)
        form.addRow(texts.LAUNCHER_WINDOW_SCALE, self.window_scale)
        form.addRow(texts.LAUNCHER_MAX_EVENTS, self.max_events)
        form.addRow(texts.LAUNCHER_MAX_DRAWN_NODES, self.max_drawn_nodes)
        form.addRow(texts.LAUNCHER_PRESETS, presets_row)

        self.hide_next = QCheckBox(texts.LAUNCHER_HIDE)
        self.hide_next.setToolTip(texts.LAUNCHER_HIDE_TIP)
        self.hide_next.setChecked(not store.value(SHOW_KEY, True, type=bool))

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(texts.LAUNCHER_START)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText(texts.LAUNCHER_CLOSE)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        column = QVBoxLayout(self)
        column.addLayout(form)
        column.addWidget(self.hide_next)
        column.addWidget(buttons)
        self.setMinimumWidth(460)
        self._style(app)

    # Combo box with the allowed words of a setting under their names, the saved one is chosen
    def _choice(self, setting: Setting, names: tuple[str, ...]) -> QComboBox:
        box = QComboBox()
        for word, name in zip(setting.choices, names, strict=True):
            box.addItem(name, word)
        box.setCurrentIndex(max(box.findData(saved(self._store, setting)), 0))
        return box

    # Spin box for a limit with the saved value
    def _limit(self, setting: Setting, tip: str) -> QSpinBox:
        box = QSpinBox()
        box.setRange(1, MAX_LIMIT)
        box.setGroupSeparatorShown(True)
        box.setValue(int(saved(self._store, setting)))
        box.setToolTip(tip)
        return box

    # Pick the JSON file with presets
    def _choose_presets(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, self._texts.LAUNCHER_PRESETS_DIALOG, self.presets.text(), "JSON (*.json)"
        )
        if path:
            self.presets.setText(path)

    # The window takes the saved theme, the app sets its own theme after it
    # Only the widgets of the window get the style, the style of the app stays for the app
    def _style(self, app: QApplication) -> None:
        name = theme.resolve(saved(self._store, settings.THEME), sys.platform, app.styleHints().colorScheme())
        palette = theme.palette_of(name)
        if palette is None:
            return
        self._fusion = QStyleFactory.create("Fusion")
        for widget in (self, *self.findChildren(QWidget)):
            widget.setStyle(self._fusion)
        self.setPalette(palette)

    # Save the settings and start the app
    def accept(self) -> None:
        store = self._store
        store.setValue(settings.LANG.env, self.language.currentData())
        store.setValue(settings.THEME.env, self.theme.currentData())
        store.setValue(settings.WINDOW_MODE.env, self.window_mode.currentData())
        store.setValue(settings.WINDOW_SCALE.env, str(self.window_scale.value() / 100))
        store.setValue(settings.MAX_EVENTS.env, str(self.max_events.value()))
        store.setValue(settings.MAX_DRAWN_NODES.env, str(self.max_drawn_nodes.value()))
        store.setValue(settings.PRESETS_FILE.env, self.presets.text().strip())
        store.setValue(SHOW_KEY, not self.hide_next.isChecked())
        store.sync()
        super().accept()
