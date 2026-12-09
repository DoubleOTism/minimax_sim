"""
Entry point for the builds made by pyside6-deploy, see .github/workflows/release.yml.
"""

import sys

from minimax_sim.__main__ import main

sys.exit(main())
