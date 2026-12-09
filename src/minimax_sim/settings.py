"""
Names, default values and allowed values of the settings.

config.py reads the settings from environment variables, the launcher of the builds offers them in a window.
Nothing from the app is imported here, so the launcher can use it before config.py reads the environment.
"""

from dataclasses import dataclass


# One setting
#   env      name of the environment variable
#   default  value when the variable is not set, None for no value
#   choices  allowed words, empty for a number or a file
@dataclass(frozen=True, slots=True)
class Setting:
    env: str
    default: str | int | float | None
    choices: tuple[str, ...] = ()


LANG = Setting("MINIMAX_LANG", "cs", ("cs", "en"))
MAX_EVENTS = Setting("MINIMAX_MAX_EVENTS", 2_000_000)
MAX_DRAWN_NODES = Setting("MINIMAX_MAX_DRAWN_NODES", 100_000)
WINDOW_MODE = Setting("MINIMAX_WINDOW_MODE", "window", ("window", "maximized", "fullscreen"))
WINDOW_SCALE = Setting("MINIMAX_WINDOW_SCALE", 0.8)
THEME = Setting("MINIMAX_THEME", "system", ("system", "light", "dark"))
PRESETS_FILE = Setting("MINIMAX_PRESETS", None)

ALL = (LANG, MAX_EVENTS, MAX_DRAWN_NODES, WINDOW_MODE, WINDOW_SCALE, THEME, PRESETS_FILE)
