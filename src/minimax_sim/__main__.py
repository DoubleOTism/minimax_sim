"""
The actual app entry point.

Launched by scripts/run.sh, or directly with python -m minimax_sim
The builds start it from deploy/main.py after the window with the settings.
"""

import sys
from pathlib import Path

import PySide6
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from minimax_sim import config
from minimax_sim.gui import theme
from minimax_sim.gui.main_window import MainWindow

# Window icon
ICON = Path(__file__).with_name("icon.svg")


# Start the Qt application and show the main window
def main() -> int:
    # The builds already have an application, the launcher window needed it
    app = QApplication.instance() or QApplication(sys.argv)
    app.setDesktopFileName("minimax-sim")
    app.setWindowIcon(QIcon(str(ICON)))
    theme.apply(app, config.THEME)

    # Which display backend Qt picked, useful when something looks wrong.
    print(
        f"Qt platform: {app.platformName()}, PySide6 {PySide6.__version__}, "
        f"theme {config.THEME}, style {app.style().name()}",
        file=sys.stderr,
    )

    window = MainWindow()
    window.show_by_config()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())