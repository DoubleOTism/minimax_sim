"""
Tests for drawing the tree.

The tree is drawn whole once and then only changed step by step,
so after any steps it must look the same as a tree drawn from scratch at that step.
The scenes are compared as pictures.
"""

import pytest
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtTest import QTest

from minimax_sim import texts
from minimax_sim.core.games.tictactoe import TicTacToe
from minimax_sim.gui import tree_view
from minimax_sim.gui.board_source import BoardSource
from minimax_sim.gui.board_view import BoardItem
from minimax_sim.gui.simulator_page import SimulatorPage
from minimax_sim.gui.tree_source import TreeSource
from minimax_sim.gui.tree_view import OPTIMAL_LINE_COLOR, TreeView
from minimax_sim.presets import BoardPreset
from minimax_sim.session.controller import Algorithm, Controller
from tests.helpers import board


# The whole scene rendered into an image of its own size
def picture(view: TreeView) -> QImage:
    rect = view.scene().sceneRect()
    image = QImage(int(rect.width()), int(rect.height()), QImage.Format.Format_ARGB32)
    image.fill(0)
    painter = QPainter(image)
    view.scene().render(painter, QRectF(image.rect()), rect)
    painter.end()
    return image


# Rosen's tree and a tic-tac-toe position with move labels, both algorithms,
# every step forward, then jumps back and forth, with and without hidden unvisited nodes
@pytest.mark.parametrize("algorithm", list(Algorithm))
@pytest.mark.parametrize("hide_unvisited", [False, True])
@pytest.mark.parametrize("game_name", ["rosen", "tictactoe"])
def test_steps_look_like_a_fresh_drawing(qt_app, rosen, algorithm, hide_unvisited, game_name):
    game = rosen if game_name == "rosen" else TicTacToe(board("XOX .O. X.."))
    controller = Controller()
    controller.load(game, game.initial_state())
    controller.set_algorithm(algorithm)
    controller.to_end()
    last = controller.total_steps - 1
    show_bounds = algorithm is Algorithm.ALPHABETA

    stepped = TreeView()
    stepped.hide_unvisited = hide_unvisited
    for position in [*range(-1, last + 1), last // 2, 3, last, -1, last // 3]:
        controller.seek(position)
        stepped.draw(controller.layout(), controller.snapshot(), show_bounds)
        fresh = TreeView()
        fresh.hide_unvisited = hide_unvisited
        fresh.draw(controller.layout(), controller.snapshot(), show_bounds)
        assert picture(stepped) == picture(fresh), position


# A different tree is drawn whole again, nothing from the old one stays
def test_new_tree_replaces_the_old_one(qt_app, rosen):
    view = TreeView()
    controller = Controller()
    controller.load(rosen, rosen.initial_state())
    controller.to_end()
    view.draw(controller.layout(), controller.snapshot(), False)

    game = TicTacToe(board("XOX .O. X.."))
    controller.load(game, game.initial_state())
    view.draw(controller.layout(), controller.snapshot(), False)
    fresh = TreeView()
    fresh.draw(controller.layout(), controller.snapshot(), False)
    assert picture(view) == picture(fresh)


# After the last step the optimal line is green, nodes and the edges leading to them
# The comparison above only checks that stepping and drawing anew agree, this checks the colour itself
def test_optimal_line_is_green(qt_app, rosen):
    controller = Controller()
    controller.load(rosen, rosen.initial_state())
    controller.to_end()
    view = TreeView()
    view.draw(controller.layout(), controller.snapshot(), False)
    green = QColor(OPTIMAL_LINE_COLOR)
    for node in controller.snapshot().principal_variation[1:]:
        assert view._edges[node].pen().color() == green
        assert view._shapes[node].pen().color() == green


# The bubble over a node of the abstract tree describes it: who moves and the leaves below, or the leaf value
# A large subtree lists only the first leaves and the count
def test_tree_source_describes_nodes(qt_app, rosen):
    source = TreeSource([("Rosen", "((3 17) (2 12))")])
    controller = Controller()
    controller.load(rosen, rosen.initial_state())

    assert source.node_tooltip(controller.node_state(()), None, 0).split("<br>") == [
        texts.TREE_NODE_MAX.format(children=2),
        texts.TREE_NODE_DEPTH.format(depth=0),
        texts.TREE_NODE_LEAVES.format(values=texts.TREE_NODE_MORE_LEAVES.format(values="3, 17, 2, 12, 15, 25, 0, 2", count=12)),
    ]

    lines = source.node_tooltip(controller.node_state((0, 0, 0)), 0, 3).split("<br>")
    assert lines[2] == texts.TREE_NODE_LEAVES.format(values="3, 17")

    leaf = (0, 0, 0, 1)
    assert source.node_tooltip(controller.node_state(leaf), 1, 4) == texts.TREE_NODE_LEAF.format(value="17", depth=4)


# Double click on the middle of a node
def double_click(view: TreeView, node) -> None:
    point = view.mapFromScene(view._shapes[node].sceneBoundingRect().center())
    QTest.mouseDClick(view.viewport(), Qt.MouseButton.LeftButton, pos=point)


# View of a tic-tac-toe tree with pictures of its nodes, drawn at the current step of the controller
def board_view(controller: Controller, show_bounds: bool) -> TreeView:
    view = TreeView()
    view.node_picture = lambda node: BoardItem(controller.node_state(node), controller.node_move(node))
    view.resize(800, 600)
    view.show()
    view.draw(controller.layout(), controller.snapshot(), show_bounds)
    return view


# Whether a node is drawn expanded, as a board
def has_board(view: TreeView, node) -> bool:
    return any(isinstance(item, BoardItem) for item in view._shapes[node].childItems())


# A double click on a reached tic-tac-toe node draws its board in place of the node, another one folds it
# A node the search has not reached cannot be expanded
# An expanded node stays expanded through the next steps and looks the same as one expanded at the last step
# Going back to the start folds every expanded node again
@pytest.mark.parametrize("algorithm", list(Algorithm))
def test_double_click_expands_node(qt_app, algorithm):
    game = TicTacToe(board("XOX .O. X.."))
    controller = Controller()
    controller.load(game, game.initial_state())
    controller.set_algorithm(algorithm)
    controller.to_end()
    last = controller.total_steps - 1
    show_bounds = algorithm is Algorithm.ALPHABETA

    # Before the start nothing is reached
    controller.seek(-1)
    stepped = board_view(controller, show_bounds)
    double_click(stepped, ())
    assert not has_board(stepped, ())

    # A few steps in the root and its first child are reached, the second child not yet
    controller.seek(3)
    stepped.draw(controller.layout(), controller.snapshot(), show_bounds)
    for node in [(), (0,), (1,)]:
        double_click(stepped, node)
    assert has_board(stepped, ()) and has_board(stepped, (0,)) and not has_board(stepped, (1,))
    for position in range(4, last + 1):
        controller.seek(position)
        stepped.draw(controller.layout(), controller.snapshot(), show_bounds)

    fresh = board_view(controller, show_bounds)
    double_click(fresh, ())
    double_click(fresh, (0,))
    assert picture(stepped) == picture(fresh)

    double_click(stepped, (0,))
    assert not has_board(stepped, (0,)) and has_board(stepped, ())

    controller.seek(-1)
    stepped.draw(controller.layout(), controller.snapshot(), show_bounds)
    assert not has_board(stepped, ())
    assert picture(stepped) == picture(board_view(controller, show_bounds))


# With expand_all every node shows its board from the start, the board of a node not reached is empty
# Stepping there and back looks the same as a tree drawn anew at that step
# A double click changes nothing and turning it off folds every node back
@pytest.mark.parametrize("algorithm", list(Algorithm))
def test_expand_all_expands_every_node(qt_app, algorithm):
    game = TicTacToe(board("XOX .O. X.."))
    controller = Controller()
    controller.load(game, game.initial_state())
    controller.set_algorithm(algorithm)
    controller.to_end()
    last = controller.total_steps - 1
    show_bounds = algorithm is Algorithm.ALPHABETA

    controller.seek(-1)
    stepped = board_view(controller, show_bounds)
    stepped.set_expand_all(True)
    for position in [*range(-1, last + 1), last // 2, -1, last]:
        controller.seek(position)
        stepped.draw(controller.layout(), controller.snapshot(), show_bounds)
        statuses = tree_view._statuses(controller.layout(), controller.snapshot())
        for node, status in statuses.items():
            assert has_board(stepped, node), (position, node)
            assert stepped._pictures[node].blank == (status in tree_view.NOT_REACHED), (position, node)
        fresh = board_view(controller, show_bounds)
        fresh.set_expand_all(True)
        fresh.draw(controller.layout(), controller.snapshot(), show_bounds)
        assert picture(stepped) == picture(fresh), position

    before = picture(stepped)
    double_click(stepped, ())
    assert picture(stepped) == before

    stepped.set_expand_all(False)
    stepped.draw(controller.layout(), controller.snapshot(), show_bounds)
    assert not any(has_board(stepped, node) for node in controller.layout().nodes)
    assert picture(stepped) == picture(board_view(controller, show_bounds))


# A tree larger than MAX_EXPANDED_NODES is left as it is and a double click still works there
def test_expand_all_skips_large_trees(qt_app, monkeypatch):
    game = TicTacToe(board("XOX .O. X.."))
    controller = Controller()
    controller.load(game, game.initial_state())
    controller.to_end()
    monkeypatch.setattr(tree_view, "MAX_EXPANDED_NODES", len(controller.layout().nodes) - 1)
    view = board_view(controller, False)
    view.set_expand_all(True)
    view.draw(controller.layout(), controller.snapshot(), False)
    assert view.has_pictures() and not view.fits_expand_all()
    assert not any(has_board(view, node) for node in controller.layout().nodes)
    double_click(view, ())
    assert has_board(view, ())


# The check box in the tic-tac-toe panel expands all nodes at once and folds them again
# In a tree larger than MAX_EXPANDED_NODES it is greyed out
def test_panel_turns_boards_on(qt_app, monkeypatch):
    page = SimulatorPage(BoardSource([BoardPreset("Empty", "... ... ...", 2, merge_symmetric=True)]))
    page.resize(1200, 800)
    page.show()
    page.controller.to_end()
    page.refresh()
    view = page.tree_view
    assert not any(has_board(view, node) for node in view._shapes)

    page.source.boards_box.setChecked(True)
    assert all(has_board(view, node) for node in view._shapes)
    page.controller.to_start()
    page.refresh()
    assert all(has_board(view, node) for node in view._shapes)
    page.source.boards_box.setChecked(False)
    assert not any(has_board(view, node) for node in view._shapes)

    assert page.source.boards_box.isEnabled()
    monkeypatch.setattr(tree_view, "MAX_EXPANDED_NODES", len(view._shapes) - 1)
    page.refresh()
    assert not page.source.boards_box.isEnabled()


# The abstract tree has no picture of its nodes, a double click and expand_all leave the tree as it is
def test_abstract_tree_does_not_expand(qt_app, rosen):
    controller = Controller()
    controller.load(rosen, rosen.initial_state())
    view = TreeView()
    view.node_picture = lambda node: None
    view.resize(800, 600)
    view.show()
    view.draw(controller.layout(), controller.snapshot(), False)
    before = picture(view)
    double_click(view, (0,))
    assert picture(view) == before
    assert not view.has_pictures()
    view.set_expand_all(True)
    view.draw(controller.layout(), controller.snapshot(), False)
    assert picture(view) == before


# Zoomed by hand, even the last leaf at the bottom right can be scrolled to the middle of the view
# Fitted to the window, the view scrolls over the tree alone
def test_zoomed_view_centres_any_node(qt_app, rosen):
    controller = Controller()
    controller.load(rosen, rosen.initial_state())
    view = TreeView()
    view.resize(800, 600)
    view.show()
    view.draw(controller.layout(), controller.snapshot(), False)
    assert view.sceneRect() == view.scene().sceneRect()

    view.zoom_in()
    view.zoom_in()
    last_leaf = max(view._shapes, key=lambda node: view._shapes[node].sceneBoundingRect().bottomRight().x())
    center = view._shapes[last_leaf].sceneBoundingRect().center()
    view.centerOn(center)
    offset = view.mapFromScene(center) - view.viewport().rect().center()
    assert offset.manhattanLength() <= 2

    view.fit_to_window()
    assert view.sceneRect() == view.scene().sceneRect()

