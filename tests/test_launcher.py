"""
Tests of launcher.py, the window with the settings of the builds.
"""

import subprocess
import sys

import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QDialog

from minimax_sim import launcher, settings


# Settings file in a temporary folder instead of the profile of the user
@pytest.fixture
def store(tmp_path) -> QSettings:
    return QSettings(str(tmp_path / "minimax_sim.ini"), QSettings.Format.IniFormat)


# The launcher must not read config.py, the environment is set only after the window
def test_import_leaves_config_unread():
    code = "import sys, minimax_sim.launcher; print('minimax_sim.config' in sys.modules)"
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "False"


# Without saved settings the environment gets the defaults, a setting without a value is removed
def test_defaults_go_to_environment(store):
    environ = {"MINIMAX_PRESETS": "old.json"}
    launcher.set_environment(store, environ)
    assert environ == {
        "MINIMAX_LANG": "cs",
        "MINIMAX_MAX_EVENTS": "2000000",
        "MINIMAX_MAX_DRAWN_NODES": "100000",
        "MINIMAX_WINDOW_MODE": "window",
        "MINIMAX_WINDOW_SCALE": "0.8",
        "MINIMAX_THEME": "system",
    }


# The window shows the saved settings and saves what is chosen in it
def test_window_saves_settings(qt_app, store):
    store.setValue(settings.LANG.env, "en")
    store.setValue(settings.WINDOW_SCALE.env, "0.6")
    dialog = launcher.LauncherDialog(store, qt_app)
    assert dialog.windowTitle() == "Simulator settings"
    assert dialog.language.currentData() == "en"
    assert dialog.window_scale.value() == 60
    assert dialog.max_events.value() == settings.MAX_EVENTS.default

    dialog.theme.setCurrentIndex(dialog.theme.findData("dark"))
    dialog.window_scale.setValue(70)
    dialog.max_drawn_nodes.setValue(5000)
    dialog.presets.setText("presets.json")
    dialog.hide_next.setChecked(True)
    dialog.accept()

    environ = {}
    launcher.set_environment(store, environ)
    assert environ["MINIMAX_LANG"] == "en"
    assert environ["MINIMAX_THEME"] == "dark"
    assert environ["MINIMAX_WINDOW_SCALE"] == "0.7"
    assert environ["MINIMAX_MAX_DRAWN_NODES"] == "5000"
    assert environ["MINIMAX_PRESETS"] == "presets.json"
    assert store.value(launcher.SHOW_KEY, type=bool) is False


# Closing the window does not start the app, with the window turned off the app starts at once
def test_launch(qt_app, store, monkeypatch):
    monkeypatch.setattr(launcher.LauncherDialog, "exec", lambda dialog: QDialog.DialogCode.Rejected)
    monkeypatch.setattr(launcher.os, "environ", {})
    assert not launcher.launch(qt_app, store)

    store.setValue(launcher.SHOW_KEY, False)
    monkeypatch.setattr(launcher.LauncherDialog, "exec", lambda dialog: pytest.fail("the window must not show"))
    assert launcher.launch(qt_app, store)
    assert launcher.os.environ["MINIMAX_LANG"] == "cs"


# Outside of Wayland Shift is read at once, without any window
def test_shift_without_wayland(qt_app, monkeypatch):
    monkeypatch.setattr(launcher, "shift_in_window", lambda *args: pytest.fail("no window outside of Wayland"))
    assert qt_app.platformName() != "wayland"
    assert not launcher.shift_held(qt_app, "Starting…")


# The small window waits at most for the given time and closes, even when no window gets the focus
def test_shift_in_window_closes_window(qt_app):
    assert not launcher.shift_in_window(qt_app, "Starting…", 50)
    assert not [widget for widget in qt_app.topLevelWidgets() if widget.isVisible()]
