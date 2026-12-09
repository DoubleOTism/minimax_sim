"""
Entry point for the builds made by pyside6-deploy, see .github/workflows/release.yml.

Shows the window with the settings first, then starts the app like python -m minimax_sim.
"""

import sys

from PySide6.QtWidgets import QApplication

from minimax_sim.launcher import launch, user_store

app = QApplication(sys.argv)
if not launch(app, user_store()):
    sys.exit(0)

# Imported only now, config.py reads the environment the launcher has set
from minimax_sim.__main__ import main

sys.exit(main())
