"""
User-facing texts.

The language comes from MINIMAX_LANG read in config.py. Can be `cs` or `en`, default `cs`.
Code always uses `texts.NAME`.
config.py is read only when the first text is used, so the launcher of the builds can import cs and en
before it puts the chosen settings into the environment.
"""

from . import cs, en

LANGUAGES = {"cs": cs, "en": en}


# Forward texts.NAME to the language chosen in config.py
def __getattr__(name: str) -> str:
    from minimax_sim import config

    return getattr(LANGUAGES[config.LANG], name)
