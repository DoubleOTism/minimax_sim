"""
Tests of gui/theme.py: which theme is used for the configured one.
"""

from PySide6.QtCore import Qt

from minimax_sim.gui.theme import resolve

DARK = Qt.ColorScheme.Dark
LIGHT = Qt.ColorScheme.Light


# On Windows in dark mode "system" takes the dark theme
def test_system_on_dark_windows_is_dark():
    assert resolve("system", "win32", DARK) == "dark"


# Light Windows and other systems keep the colours of the desktop
def test_system_stays_elsewhere():
    assert resolve("system", "win32", LIGHT) == "system"
    assert resolve("system", "linux", DARK) == "system"


# A theme chosen by hand is never changed
def test_chosen_theme_stays():
    assert resolve("light", "win32", DARK) == "light"
    assert resolve("dark", "linux", LIGHT) == "dark"
