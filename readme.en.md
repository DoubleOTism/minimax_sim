# minimax_sim

[Česká verze](readme.md)

Step-by-step simulator of minimax and alpha-beta pruning. Seminar project for 4IZ504 at the Prague University of Economics and Business.

Python 3.12+ and PySide6. Tested on Arch Linux with KDE Plasma on Wayland and on Windows (including the Python install done by the setup script).

The interface is in Czech by default. For English, uncomment `MINIMAX_LANG=en` in `scripts/run.sh` or `scripts\windows\run.ps1`.

## Download

Ready builds are in [Releases](https://github.com/DoubleOTism/minimax_sim/releases), nothing is installed:

- Windows: `minimax_sim.exe`, starts with a double click. The exe is not signed, so Windows shows SmartScreen the first time. Run it through "More info" and "Run anyway".
- Linux: `minimax_sim-linux`, run `chmod +x minimax_sim-linux` before the first start. Needs glibc 2.35 or newer (Ubuntu 22.04, Debian 12 and newer). On X11 `libxcb-cursor0` (Ubuntu, Debian) or `xcb-util-cursor` (Arch) may be missing.

The file unpacks itself into a temporary folder at every start, so starting takes a few seconds. The builds use the defaults from `config.py`, other values are set with environment variables as in `scripts/run.sh`, for English set `MINIMAX_LANG=en`.

A build is made automatically when a `v*` tag (for example `v1.0`) is pushed to GitHub, see `.github/workflows/release.yml`. The same build can be made by hand for the system it runs on:

```sh
pip install . zstandard
cd deploy
pyside6-deploy -c pysidedeploy.spec -f
```

## Running from source

With the system Python:

```sh
sudo pacman -S pyside6
./scripts/run.sh --system
```

With PySide6 from pip in a virtual environment (creates `.venv`, needed once):

```sh
./scripts/setup.sh
./scripts/run.sh
```

X11 probably also needs `sudo pacman -S xcb-util-cursor xcb-util-wm xcb-util-image xcb-util-keysyms xcb-util-renderutil`.
Not tried on X11 yet.

Settings are changed in `scripts/run.sh`.

### Windows

```bat
scripts\windows\setup.cmd
scripts\windows\run.cmd
```

`setup.cmd` creates `.venv` and installs the app into it, needed once. If Windows has no Python 3.12 or newer, it first downloads the installer from python.org and installs Python for the current user only. Both files can also be started with a double click.

With Python already installed on Windows, without `.venv`:

```bat
py -m pip install pyside6
scripts\windows\run.cmd -System
```

The scripts are written in PowerShell (`scripts\windows\setup.ps1`, `scripts\windows\run.ps1`), the `.cmd` files only start them with `-ExecutionPolicy Bypass`. It applies to that one run only, Windows settings stay the same. App settings are changed in `scripts\windows\run.ps1`.

## Controls

Arrow keys step, Home and End jump to the start and the end, Space starts the playback. Ctrl + mouse wheel zooms, Ctrl + 0 fits the tree to the window, F9 hides the side panel.

## Custom trees and positions

A tree is written in Rosen's notation, an inner node is a list of its children in parentheses and a leaf is a number:

```
( (((3 17) (2 12)) ((15) (25 0))) (((2 5) (3)) ((2 14))) )
```

For a one-off tree, paste it into the panel on the right and load it with Ctrl + Enter. A tic-tac-toe position is clicked on the board and loaded with the Load position button.

To have a tree or a position offered in the presets on every start, add it to a JSON file, `presets.example.json` is a sample:

```json
{
  "trees": {
    "Tree name in the menu": "((3 12 8) (2 4 6) (14 5 2))"
  },
  "tictactoe": {
    "Position name in the menu": {
      "board": "O.. .X. ...",
      "depth_limit": 3,
      "prefer_fast": true,
      "merge_symmetric": false,
      "boards_in_nodes": false
    }
  }
}
```

Both parts are optional. `trees` holds trees in Rosen's notation as above. `tictactoe` holds tic-tac-toe positions:

- `board` is the board row by row, `.` is an empty cell, spaces are ignored
- `depth_limit` is the depth limit, `null` means no limit
- `prefer_fast` is "A faster win is worth more", on when left out
- `merge_symmetric` is "Merge symmetric moves", off when left out
- `boards_in_nodes` turns on "Show boards in nodes" in the panel, off when left out. It only turns the option on, a preset without it does not turn it off

The file is turned on in `scripts/run.sh` with `MINIMAX_PRESETS`.

## Tests

With the system Python:

```sh
sudo pacman -S python-pytest
PYTHONPATH=src python -m pytest
```

In the `.venv` virtual environment:

```sh
.venv/bin/python -m pytest
```

On Windows:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

## Documentation

How the simulator is built, how its parts talk to each other and how to add a new game or algorithm is described in the technical manual [`docs/manual.en.md`](docs/manual.en.md), the Czech version is [`docs/manual.md`](docs/manual.md). Every function and class has a short English comment in the code.

## License

MIT, see [`LICENSE`](LICENSE).
