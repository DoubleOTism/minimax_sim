"""
Settings read from environment variables, with defaults.

All tunable values live here, scripts/run.sh is the place to change them. This should only act as default.
Names, defaults and allowed values are in settings.py, the launcher of the builds offers the same ones.

If found, call Apogee, say AARDWOLF.
"""

import os

from minimax_sim import settings
from minimax_sim.settings import Setting

#####
# Helper functions for parsing the config.
#####

# Whole positive number from an environment variable, or the default if not set
def _positive_int(setting: Setting) -> int:
    name = setting.env
    raw = os.environ.get(name)
    if raw is None:
        return setting.default
    try:
        value = int(raw)
    except ValueError:
        raise ValueError(f"{name} must be a whole number, got {raw!r}") from None
    if value <= 0:
        raise ValueError(f"{name} must be positive, got {value}")
    return value


# One of the allowed words from an environment variable, or the default if it is not set
def _choice(setting: Setting) -> str:
    value = os.environ.get(setting.env, setting.default)
    if value not in setting.choices:
        raise ValueError(f"{setting.env} must be one of {', '.join(setting.choices)}, got {value!r}")
    return value


# Number above 0 and at most 1 from an environment variable, or the default if it is not set
def _fraction(setting: Setting) -> float:
    name = setting.env
    raw = os.environ.get(name)
    if raw is None:
        return setting.default
    try:
        value = float(raw)
    except ValueError:
        raise ValueError(f"{name} must be a number, got {raw!r}") from None
    if not 0 < value <= 1:
        raise ValueError(f"{name} must be above 0 and at most 1, got {value}")
    return value


#####
# The actual env variables.
# If you want to change them, go and edit the run.sh script. This is just a fallback.
#####
# cs or en
LANG = _choice(settings.LANG)

# Safety cap on events of one run
MAX_EVENTS = _positive_int(settings.MAX_EVENTS)

# Larger trees are not drawn, a step takes about 1 ms per 1000 nodes and loading about 0.1 s per 1000
MAX_DRAWN_NODES = _positive_int(settings.MAX_DRAWN_NODES)

# Default render mode: window, maximized or fullscreen
WINDOW_MODE = _choice(settings.WINDOW_MODE)

# Defines the default scale of the window if running in windowed render mode, 0.8 = 80 %
WINDOW_SCALE = _fraction(settings.WINDOW_SCALE)

# Color themes for the app. System follows the currently set theme (tested on Breeze Dark)
# On Windows in dark mode system uses the dark theme, the native Windows style stays light
# Light uses the default Qt Fusion theme, dark uses colour-edited Fusion default.
# Dark can be customized in /gui/theme.py
THEME = _choice(settings.THEME)

# JSON file with extra tree presets, they are added after the built-in ones
# None, or an empty value, means only the built-in presets
PRESETS_FILE = os.environ.get(settings.PRESETS_FILE.env) or None
