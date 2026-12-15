# Technical manual

[Česká verze](manual.md)

Installation and controls are in the [readme](../readme.en.md).

Every function and class has a short English comment in the code.

## Development

You need Python 3.12 or newer and PySide6. `scripts/setup.sh` (on Windows `scripts\windows\setup.cmd`) creates `.venv` and installs the project as editable with pytest and ruff. Changes in `src` then take effect without another install.

```sh
.venv/bin/python -m pytest
.venv/bin/python -m ruff check
```

Run the tests from the project root. GUI tests run without a display, `tests/conftest.py` sets `QT_QPA_PLATFORM=offscreen` for them.

## Structure

```
minimax_sim/
├── .github/workflows/
│   └── release.yml             builds for Windows and Linux when a tag is pushed
├── deploy/
│   ├── main.py                 entry point of the builds, starts the launcher first
│   ├── pysidedeploy.spec       settings of pyside6-deploy
│   └── icon.ico, icon.png      file icon of the builds
├── docs/
│   ├── manual.md               Czech manual
│   └── manual.en.md            this manual
├── scripts/
│   ├── setup.sh                creates .venv and installs the project
│   ├── run.sh                  start and settings on Linux
│   └── windows/
│       ├── setup.ps1           the same for Windows, downloads Python if needed
│       ├── setup.cmd           starts setup.ps1
│       ├── run.ps1             start and settings on Windows
│       └── run.cmd             starts run.ps1
├── src/minimax_sim/
│   ├── __main__.py             entry point, python -m minimax_sim
│   ├── config.py               reads the settings from environment variables
│   ├── settings.py             names, defaults and allowed values of the settings
│   ├── launcher.py             settings window of the builds
│   ├── icon.svg                window icon
│   ├── numbers.py              how numbers, infinity, ≤ and ≥ are written
│   ├── presets.py              built-in presets and reading the JSON file
│   ├── core/
│   │   ├── events.py           search events
│   │   ├── game.py             the Game interface
│   │   ├── search.py           minimax and alpha-beta
│   │   └── games/
│   │       ├── abstract_tree.py    abstract tree and the Rosen notation parser
│   │       └── tictactoe.py        tic-tac-toe and symmetries
│   ├── session/
│   │   ├── trace.py            lazy reading of events
│   │   ├── snapshot.py         state of the tree at a step
│   │   ├── layout.py           node positions
│   │   ├── narration.py        sentence for the Current step section
│   │   ├── stats.py            counters for the algorithm comparison
│   │   └── controller.py       controller of one tab
│   ├── gui/
│   │   ├── main_window.py      window, tabs, toolbar and status bar
│   │   ├── simulator_page.py   one tab
│   │   ├── tree_view.py        drawing the tree
│   │   ├── side_panel.py       side panel
│   │   ├── tree_source.py      abstract tree input
│   │   ├── board_source.py     tic-tac-toe input
│   │   ├── board_view.py       drawing the tic-tac-toe board
│   │   ├── help_button.py      question mark button
│   │   └── theme.py            light and dark palette
│   └── texts/
│       ├── __init__.py         language choice
│       ├── cs.py               Czech texts
│       └── en.py               English texts
├── tests/
│   ├── conftest.py             Qt without a display
│   ├── helpers.py              shared test helpers
│   └── test_*.py               tests, one file per module
├── presets.example.json        sample of custom presets
├── pyproject.toml              package, dependencies, pytest and ruff settings
├── .gitattributes              .cmd files with CRLF line endings
├── LICENSE
├── readme.md                   Czech readme
└── readme.en.md
```

The code in `src/minimax_sim` is split into the packages `core`, `session` and `gui`. `core` has the game rules and the algorithms, `session` steps through one run and `gui` has everything that uses Qt. Imports only go from the top down, so `core` and `session` can be tested without a window.

`config.py` reads the settings from environment variables, the names of the variables, the defaults and the allowed values are in `settings.py`. Czech and English texts are in the `texts` package, presets in `presets.py`, and the way numbers, infinity, ≤ and ≥ are written is in `numbers.py`.

Each tab has its own `SimulatorPage` and `Controller`. The toolbar at the bottom controls the one that is shown. Switching tabs stops the playback and the toolbar drop-downs take over the options of the new tab's controller. Their signals are blocked meanwhile, otherwise the run would start again.

## Data flow

The game input (`TreeSource` or `BoardSource`) builds a game and sends it with the `game_requested(game, depth_limit)` signal. `SimulatorPage` passes it to `Controller.load()`, which computes the tree layout and creates a `Trace` over the `minimax()` or `alphabeta()` generator.

A step then only moves `Controller.position`, the index of the last applied event. The algorithm's generator waits between steps and `Trace` reads from it with `next()` only as many events as the step needs, plus one more to know whether the step is the last one. After five steps about six events have been read and the rest of the tree has not been searched yet. The whole run is read only when jumping to the end.

Finally `SimulatorPage.refresh()` takes the snapshot, the explanation and the counters from the controller and passes them to the tree and the panel.

## Algorithms and events

Minimax and alpha-beta in `core/search.py` are recursive generators. They do not return values right away, they yield the events from `core/events.py`. `Enter` comes on entering a node and carries α and β from the parent. `Leaf` carries the value of a leaf. `BoundUpdate` comes when α or β changes, and `Prune` when the rest of the children is skipped. `Exit` closes a node with its value, best move and whether the value is exact or only an upper or lower bound. At the end the generator returns the value of the root and the best move, the recursion is chained with `yield from`.

One step in the app is one event. A node is identified by the path of move indices from the root, `()` is the root and `(0, 1)` the second child of the first child. Searching right to left does not change the indices, only the order of the visits.

The pruning rule is set by `prune_on_equal`, `True` prunes on α ≥ β, `False` only on α > β. When no child is left, no `Prune` is yielded.

Alpha-beta is fail-soft, so it returns the best value found even when it lies outside the bounds. On entering a node it remembers the α and β it came with. If nothing below the node was pruned, or the result lies between those entry bounds, the value is exact. If it is less than or equal to the entry α, it is an upper bound, otherwise a lower bound. Whether something in the subtree was pruned is passed up by `_alphabeta` as the second part of its return value. The tree then shows the bound with ≤ or ≥.

For the abstract tree the panel lets you choose whether MAX or MIN moves first in the root. The game keeps this in the state `TreeState(node, is_max)`, where `is_max` flips with every move, and the choice is passed as `AbstractTree(tree, root_is_max=False)`. Switching it reloads the last loaded tree, not text typed into the field and not loaded yet. Tic-tac-toe has no such option. Who moves follows from the board, so the other player's view is a position where O moves.

The search order is chosen in the toolbar at the bottom of the window, left to right by default. In `minimax()` and `alphabeta()` it is set by the `right_to_left` parameter and `_move_order()` returns the order of the children. Right to left only reverses the order in which the children are tried. Move indices, node ids and the drawing stay the same, so the same node is always in the same place. When two children have the same value, the best one stays the one tried first, so right to left it is the one further right. `Prune` lists the skipped indices in the order they would have been tried.

## Stepping

`Trace` reads events from the generator lazily (lazy evaluation) and keeps them for stepping back. After `MAX_EVENTS` events it stops reading and stores an error that the panel shows.

`Snapshot.build()` builds the state of the tree by replaying the events from the start. It keeps a stack of open nodes. `Enter` pushes the node and marks its parent as a node on the path. `Leaf` and `Exit` pop the node and the parent becomes active again. `Prune` marks the skipped direct children as pruned. That their whole subtrees are pruned too is worked out later by the drawing. After the last step the snapshot builds the optimal line by following the best moves of the `Exit` events from the root.

A step back therefore undoes nothing, it just replays one event less. The controller keeps the last snapshot under a key made of the position and whether the run has been read to the end. The last step looks different once it is certain that nothing comes after it, the optimal line appears.

`layout()` computes the node positions once when a game is loaded, for the whole tree down to the depth limit. The whole tree is drawn so that unvisited and pruned branches are visible too. Leaves get x 0, 1, 2 from the left, a parent sits in the middle above its children and y is the depth. A tree larger than `MAX_DRAWN_NODES` is not laid out and not drawn.

`explain()` in `narration.py` builds the sentence for the Current step section from earlier events only. For a finished child it reads the events backwards up to the parent's `Enter` and collects the values of the children that finished before. If there are none, the parent takes the value for now. Otherwise it compares it with the best one so far and says whether the parent takes it, keeps the old one or already has the same. For a prune it takes the bounds from the node's last `BoundUpdate` or `Enter`. It remembers nothing, so it works for every game and both search orders.

Changing the algorithm, the pruning rule or the order drops the run and starts from zero. The counters in the Algorithm comparison table run both algorithms in full on their own, independent of the stepping. They are computed once and again only when a game is loaded or the pruning rule or order changes. When a run hits `MAX_EVENTS`, the counter of that algorithm stays empty and the table shows a question mark.

## Drawing

`TreeView` draws the tree once and in later steps changes only the nodes that look different than before. The look of a node is its status, whether it lies on the optimal line, its value text and whether it is hidden. `_update` compares it with `_looks` from the previous step and skips nodes whose look is the same. A step therefore costs about the same on a large tree as on a small one. α and β are drawn again on every step, only next to the active node and its ancestors, and not for leaves.

An edge and its move label belong to the child they lead to. Edges are drawn first, then labels and nodes last, so the nodes cover the ends of the edges.

A double click replaces a reached node with a picture of its position, which the game input provides in `node_picture`. When a step back makes the node unreached again, it folds back. A new game cancels all expansions. The Show boards in nodes option in the tic-tac-toe panel (`expand_all`) expands all nodes of the tree at once, but only in a tree of at most `MAX_EXPANDED_NODES` nodes, otherwise it is greyed out. A node the search has not reached has an empty board (`BoardItem.set_blank`), the position shows when the search gets there. A double click does nothing while it is on and turning it off folds all nodes. A tic-tac-toe preset turns it on with `boards_in_nodes` set to `true` and off with `false`, without the key it leaves the option as it is.

After zooming by hand the scroll area grows by half the window on every side, so even the outermost leaf can be moved to the middle. With following turned on the view keeps the active node in sight, after the end of the run the end of the optimal line.

When the system colour palette changes while the app is running, the whole tree is drawn again. Node sizes, spacing and the colour of the optimal line are constants at the top of `tree_view.py`.

## Tic-tac-toe

The board is a tuple of nine cells row by row from the top left corner, a cell holds `"X"`, `"O"` or an empty string. A move is the index of an empty cell and is shown on the edge as `a1` to `c3`, columns go from the left and rows from the top. X moves when both players have the same number of marks. `TicTacToe` rejects a position that cannot happen in a game, such as both players winning or a move after a win.

A win is worth 10, with `prefer_fast` 10 plus the number of empty cells, so an earlier win is worth more. A win for O is negative, a draw is 0. At the depth limit `evaluate` returns the number of lines X can still fill minus the number of lines for O. It is at most 8 in absolute value, so an estimate never beats a real win.

Symmetries are handled by `canonical()`. It rearranges the board eight times by the permutations in `SYMMETRIES` (four rotations, each also mirrored) and returns the smallest result. With `merge_symmetric`, `moves()` computes the canonical form of the position after each move and keeps the move only if it has not seen that position yet.

## Formats

In Rosen's notation the children of an inner node are in parentheses and a leaf is a number:

```
( (((3 17) (2 12)) ((15) (25 0))) (((2 5) (3)) ((2 14))) )
```

Spaces and new lines do not matter. Numbers can be negative and decimal, the parser rejects `inf` and `nan`. A parsing error includes the position in the text where it happened.

A tic-tac-toe board is written as 9 characters row by row from the top, `X`, `O` or `.` for an empty cell. Spaces are ignored, so you can write `X.. .O. ..X`.

The file with custom presets is described in the readme. If it has an error, the app does not start and prints what is wrong.

## Settings

| Variable                  | Default   | What it does                          |
| ------------------------- | --------- | ------------------------------------- |
| `MINIMAX_LANG`            | `cs`      | language, `cs` or `en`                |
| `MINIMAX_MAX_EVENTS`      | `2000000` | event limit of one run                |
| `MINIMAX_MAX_DRAWN_NODES` | `100000`  | largest tree that is drawn            |
| `MINIMAX_WINDOW_MODE`     | `window`  | `window`, `maximized` or `fullscreen` |
| `MINIMAX_WINDOW_SCALE`    | `0.8`     | share of the screen the window takes  |
| `MINIMAX_THEME`           | `system`  | `system`, `light` or `dark`           |
| `MINIMAX_PRESETS`         | none      | JSON file with custom presets         |

The variables are set in `scripts/run.sh` and `scripts\windows\run.ps1`, where they are ready as commented-out lines. A wrong value stops the app on start with an error that explains the problem.

The builds from `deploy/` show a window from `launcher.py` with the same choices at the start instead. It saves them with `QSettings` in the profile of the user (`%APPDATA%\minimax_sim\minimax_sim.ini` on Windows, `~/.config/minimax_sim/minimax_sim.ini` on Linux) and puts them into environment variables before `config.py` is imported, so the rest of the app does not know about the launcher. The window shows at every start until Do not show next time is checked, Shift held at the start shows it again. On Wayland only a window with the focus learns the state of the keys, so a small Starting… window shows there for at most a second before Shift is read. `launcher.py` must not import `config.py`, `test_launcher.py` checks that. A run from the source never shows the window.

The whole tic-tac-toe game from the empty board has 549 946 nodes, so it is not drawn. With merged symmetries it has 58 524 nodes and can be drawn.

## Adding a game

The algorithms, stepping, drawing, explanation and counters work only with the `Game` interface from `core/game.py` and with the events. A new game needs this:

1. Rules in `core/games/`. The class needs the methods `initial_state`, `is_max_turn`, `moves`, `apply`, `is_terminal`, `utility`, `evaluate` and `move_label`, it does not have to inherit from anything. States must be immutable and `moves()` must return the moves for the same state always in the same order, because the move index is part of the node id.
2. A game input in `gui/`, `board_source.py` is the model. The page needs the `game_requested` signal and the methods `request_load`, `show_message`, `show_node`, `node_tooltip` and `node_picture` from it. A game without a picture of its positions returns `None` from `node_picture`, like `tree_source.py`.
3. A tab in `MainWindow.__init__` through `_add_page(SimulatorPage(...), ...)`.
4. Texts in both `texts/cs.py` and `texts/en.py`.
5. Tests following `test_tictactoe.py`. If an independent solver can be written, it can be used for checking the same way as in `test_tictactoe_reference.py`.

## Adding an algorithm

An algorithm that yields the same events needs a new generator in `search.py`, a value in `Algorithm`, a branch in `Controller._new_search()`, an item in the toolbar and texts.

An algorithm with a new kind of node, such as expectimax with chance nodes, is more work. A new event in `events.py` has to go through `Snapshot.build()`, `explain()` and `count()`. `Game` has to tell that chance moves in a node and with what probability. `LayoutNode` and `TreeView` only know MAX and MIN so far, so they need a third node shape.

## Texts

`texts/__init__.py` picks the language from `MINIMAX_LANG` only when the first text is used, so the launcher can use `texts.cs` and `texts.en` before `config.py` is read. A new text goes into both files under the same name and with the same `{...}`, otherwise `test_texts.py` fails.

## Tests

The tests are in the `tests` folder, one file per module. `test_search.py` checks the exact order of events on Rosen's example, computed by hand, for both pruning rules and for MIN in the root.

`test_tictactoe_reference.py` has its own tic-tac-toe solver that uses nothing from the project. The board is a string of nine characters, it writes its own lines and rules and computes the value with plain recursive minimax. The test goes through all 3^9 fillings of the board and checks that `TicTacToe` accepts exactly the 5 478 reachable positions. Then in all open positions with three and four marks it compares the value with the solver for minimax, for alpha-beta with both pruning rules in both orders and for both algorithms with merged symmetries, always with `prefer_fast` on and off.

`test_tree_view.py` draws the tree step by step and after every step and after several jumps back and forth compares it as an image with a tree drawn from scratch. Incremental drawing therefore cannot show anything different from drawing the whole tree.
