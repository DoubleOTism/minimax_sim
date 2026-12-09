"""
Draws the game tree from a Layout and a Snapshot.

The Layout gives each node a position in abstract units, leaves at x = 0, 1, 2, ...
and levels at y = 0, 1, 2, ... This module turns them into pixels and draws
the nodes and edges on a QGraphicsScene shown in a scrollable QGraphicsView.

A new tree is drawn whole once, every step after that only changes the nodes
that look different than before. A step therefore costs about the same
on a small and on a large tree.

Nodes follow Rosen's notation, MAX nodes are squares and MIN nodes are circles.
The Snapshot decides how each node looks (active, on the path, done, pruned)
and which value it shows. After the last step the optimal line from the root
is drawn in green.
Edges carry the label of their move when the game has one, and a game can show
a bubble with more about a node when the mouse stays over it.
A game with a picture of its positions lets a double click expand a node the search has reached,
the picture is then drawn in place of the node and the edges lead out of it.
A node the search has not reached, also after going back, is folded again.
With expand_all every node of the tree is expanded from the start, as long as the tree has at most
MAX_EXPANDED_NODES nodes. A picture with set_blank() is then drawn empty in a node the search
has not reached, the position shows when the search gets there.
Colours come from the system theme, so the tree works in light and dark mode.
"""

from collections.abc import Callable

from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetricsF,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QResizeEvent,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QAbstractGraphicsShapeItem,
    QGraphicsItem,
    QGraphicsLineItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsSimpleTextItem,
    QGraphicsView,
    QToolTip,
)

from minimax_sim.core.events import NodeId
from minimax_sim.numbers import number_text, value_text
from minimax_sim.session.layout import Layout
from minimax_sim.session.snapshot import NodeState, Snapshot, Status

# Size of one node in pixels
NODE_SIZE = 40

# Distance between neighbouring leaves, in node sizes
X_SPACING = 1.6

# Distance between levels, in node sizes
# Between two expanded nodes the edge must still be seen, under the value and around the move label
Y_SPACING = 3.4

# Line width of nodes and edges in pixels, the active node and its path get double
LINE_WIDTH = 2

# Opacity of the fill of nodes on the path and on the optimal line, 0 to 255
PATH_FILL_ALPHA = 90

# Colour of the optimal line, readable on both light and dark background
OPTIMAL_LINE_COLOR = "#3aa655"

# Size of the α and β text next to a node, in node sizes
BOUNDS_TEXT_SIZE = 0.3

# Size of the move label on an edge, in node sizes
LABEL_TEXT_SIZE = 0.35

# Where the label sits on its edge, 0 is the parent and 1 the child
# Closer to the child the edges of one parent are further apart, so the labels do not overlap
LABEL_POSITION = 0.6

# Free space left and right of the label text, in pixels
LABEL_PADDING = 2

# Key under which a drawn node keeps its id, so the bubble knows which node is under the mouse
NODE_KEY = 0

# Limits of the zoom when the tree is fitted to the window, 1 means one scene pixel is one screen pixel
MIN_ZOOM = 0.75
MAX_ZOOM = 5.0

# Limits of the zoom by hand, wider than for fitting
MIN_HAND_ZOOM = 0.2
MAX_HAND_ZOOM = 6.0

# How much one step of zooming in or out changes the zoom
ZOOM_STEP = 1.25

# Free space kept around the active node when the view follows it, in node sizes
FOLLOW_MARGIN = 2

# Size of the picture in an expanded node, in pixels
# Neighbouring leaves are X_SPACING node sizes apart, two expanded leaves must not overlap
PICTURE_SIZE = 46

# Free space between the picture and the frame of an expanded node, in pixels
# The corners of the picture must stay inside the round corners of a MIN frame drawn with the double line,
# that needs FRAME_RADIUS * (1 - 1 / sqrt(2)) + LINE_WIDTH pixels, about 5.5
FRAME_MARGIN = 6

# Radius of the round corners of an expanded MIN node, a MAX node keeps sharp corners
FRAME_RADIUS = 12

# Free space between an expanded node and its value below it, in pixels
VALUE_GAP = 2

# Largest tree in which expand_all expands every node
# The whole tree of depth 3 from the empty board without merged symmetries has 586 nodes
MAX_EXPANDED_NODES = 600

# Statuses of nodes the search has not gone through, such a node cannot be expanded by a double click
NOT_REACHED = (Status.UNVISITED, Status.PRUNED)

# Free space around the tree, from the centres of the outer nodes to the edge of the scene, in pixels
# An expanded leaf at the bottom with its value under it must fit in
TREE_MARGIN = 64


# Scrollable view of the tree, MAX nodes are squares and MIN nodes are circles
class TreeView(QGraphicsView):
    # Empty view, draw() puts a tree in it
    def __init__(self) -> None:
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Dragging with the mouse moves the tree, zooming keeps the point under the mouse in place
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)

        # Whether the zoom follows the window size, zooming by hand turns it off
        self._follows_window = True

        # Whether nodes the search has not reached yet are left out
        self.hide_unvisited = False

        # Whether the view scrolls so the active node stays visible, matters only when zoomed in
        self.follow_active = True

        # Text of the bubble over a node, an empty text shows no bubble
        self.node_tooltip: Callable[[NodeId], str] | None = None

        # Picture of the position in a node, drawn when the node is expanded, None if the game has none
        self.node_picture: Callable[[NodeId], QGraphicsItem | None] | None = None

        # Whether every node is expanded, only in a tree with at most MAX_EXPANDED_NODES nodes
        self.expand_all = False

        # Nodes expanded by a double click or by expand_all, they stay expanded until the next tree
        self._expanded: set[NodeId] = set()

        # Layout that is drawn and the last snapshot with show_bounds, None while nothing is drawn
        self._layout: Layout | None = None
        self._last_draw: tuple[Snapshot, bool] | None = None

        # Drawn items by node id, an edge and a label belong to the child they lead to
        self._edges: dict[NodeId, QGraphicsLineItem] = {}
        self._labels: dict[NodeId, QGraphicsRectItem] = {}
        self._shapes: dict[NodeId, QAbstractGraphicsShapeItem] = {}
        self._values: dict[NodeId, QGraphicsSimpleTextItem] = {}

        # Patches of the background under the values of expanded nodes, they hide the edges under the value
        self._value_patches: dict[NodeId, QGraphicsRectItem] = {}
        self._pictures: dict[NodeId, QGraphicsItem] = {}

        # How each node looked at the last step, see _update
        self._looks: dict[NodeId, tuple[Status, bool, str, bool]] = {}

        # α and β texts drawn at the last step
        self._bounds: list[QGraphicsItem] = []

    # Bring the drawing in line with the snapshot
    # A different layout is drawn whole first, then only the nodes that changed are touched
    # With show_bounds the active node and its ancestors get their α and β next to them
    def draw(self, layout: Layout, snapshot: Snapshot, show_bounds: bool) -> None:
        if layout is not self._layout:
            self._expanded.clear()
            self._build(layout)
        self._last_draw = (snapshot, show_bounds)
        self._update(snapshot, show_bounds)

        # Scroll only as much as needed to keep the active node in sight
        # After the last step there is no active node, the view goes to the end of the optimal line
        target = snapshot.active
        if target is None and snapshot.principal_variation:
            target = snapshot.principal_variation[-1]
        if self.follow_active and target is not None:
            center = self._position(layout, target)
            margin = NODE_SIZE * FOLLOW_MARGIN
            self.ensureVisible(QRectF(center.x() - margin, center.y() - margin, 2 * margin, 2 * margin))

    # Create every edge, label and node of a new tree, how they look is set by _update
    def _build(self, layout: Layout) -> None:
        self._clear_scene()
        self._layout = layout
        scene = self.scene()

        # The scene always spans the whole tree, so it does not move when nodes are hidden
        # A tree of a different size gets fitted to the window again
        tree_rect = self._tree_rect(layout)
        if scene.sceneRect() != tree_rect:
            scene.setSceneRect(tree_rect)
            self.fit_to_window()

        # Edges first, so the nodes cover their ends, each edge belongs to the child it leads to
        for layout_node in layout.nodes.values():
            start = self._position(layout, layout_node.node)
            for child in layout_node.children:
                end = self._position(layout, child)
                self._edges[child] = scene.addLine(start.x(), start.y(), end.x(), end.y())

        # Move labels after all edges, so no edge crosses a label
        for layout_node in layout.nodes.values():
            start = self._position(layout, layout_node.node)
            for child in layout_node.children:
                label = layout.nodes[child].label
                if label:
                    end = self._position(layout, child)
                    self._labels[child] = self._add_label(start + (end - start) * LABEL_POSITION, label)

        # Nodes last, so they cover the ends of the edges
        for node in layout.nodes:
            self._add_node(node)

    # Create the shape of one node with its value text, the value is a child of the shape,
    # so it hides and shows with it
    # An expanded node is a frame with the picture of its position
    def _add_node(self, node: NodeId) -> None:
        layout_node = self._layout.nodes[node]
        center = self._position(self._layout, node)
        if node in self._expanded:
            picture = self.node_picture(node)
            shape = self._add_frame(center, layout_node.is_max, picture)
            self._pictures[node] = picture
        else:
            rect = QRectF(center.x() - NODE_SIZE / 2, center.y() - NODE_SIZE / 2, NODE_SIZE, NODE_SIZE)
            shape = self.scene().addRect(rect) if layout_node.is_max else self.scene().addEllipse(rect)
        shape.setData(NODE_KEY, node)
        self._shapes[node] = shape
        if node in self._expanded:
            self._value_patches[node] = self._add_patch(shape)
        self._values[node] = self._add_value(shape)

    # Draw one node again after it was expanded or folded, the rest of the tree stays
    # Its look is forgotten, so the next _update styles it
    def _redraw_node(self, node: NodeId) -> None:
        self.scene().removeItem(self._shapes[node])
        self._value_patches.pop(node, None)
        self._pictures.pop(node, None)
        self._looks.pop(node, None)
        self._add_node(node)

    # Change only what looks different than at the last step
    # The look of a node is its status, whether it is on the optimal line, its value text and whether it is hidden
    def _update(self, snapshot: Snapshot, show_bounds: bool) -> None:
        statuses = _statuses(self._layout, snapshot)

        # With expand_all every node gets its picture, reached or not
        # Otherwise a step back can leave an expanded node unreached again, it folds back into a plain node
        if self._expands_all():
            for node in statuses:
                if node not in self._expanded:
                    self._expanded.add(node)
                    self._redraw_node(node)
        else:
            for node in [node for node in self._expanded if statuses[node] in NOT_REACHED]:
                self._expanded.remove(node)
                self._redraw_node(node)

        # Optimal line from the root, empty until the run is over
        line = set(snapshot.principal_variation)

        for node, status in statuses.items():
            node_state = snapshot.nodes.get(node)
            on_line = node in line
            look = (status, on_line, _value_text(node_state), self._is_hidden(status))
            if self._looks.get(node) == look:
                continue
            self._looks[node] = look
            self._restyle(node, *look)

        # α and β are only next to the active node and its ancestors, a few items drawn again every step
        # Leaves only get a value, their bounds tell nothing
        for item in self._bounds:
            self.scene().removeItem(item)
        self._bounds = []
        if show_bounds:
            for node in snapshot.path:
                if self._layout.nodes[node].children:
                    node_state = snapshot.nodes[node]
                    self._bounds.append(self._add_bounds(node, node_state.alpha, node_state.beta))

    # Give one node, the edge leading to it and its label the look of its status
    def _restyle(self, node: NodeId, status: Status, on_line: bool, value_text: str, hidden: bool) -> None:
        palette = self.palette()
        shape = self._shapes[node]
        shape.setVisible(not hidden)
        shape.setPen(self._pen(status, on_line))
        shape.setBrush(self._brush(status, on_line))

        # Value in the middle of the node, centred again because the width of the text changes
        # An expanded node has its picture in the middle, the value goes under it on a patch of the background
        value = self._values[node]
        value.setText(value_text)
        size = value.boundingRect()
        center = shape.boundingRect().center()
        x = center.x() - size.width() / 2
        patch = self._value_patches.get(node)
        set_blank = getattr(self._pictures.get(node), "set_blank", None)
        if set_blank is not None:
            set_blank(status in NOT_REACHED)
        if patch is None:
            value.setBrush(palette.highlightedText() if status is Status.ACTIVE else palette.text())
            value.setPos(x, center.y() - size.height() / 2)
        else:
            value.setBrush(palette.text())
            y = center.y() + self._half_size(node) + VALUE_GAP
            value.setPos(x, y)
            patch.setRect(QRectF(x - LABEL_PADDING, y, size.width() + 2 * LABEL_PADDING, size.height()))
            patch.setVisible(bool(value_text))

        # The root has no edge and no label, each edge looks like the child it leads to
        edge = self._edges.get(node)
        if edge is not None:
            edge.setVisible(not hidden)
            edge.setPen(self._pen(status, on_line))
        label = self._labels.get(node)
        if label is not None:
            label.setVisible(not hidden)
            text = label.childItems()[0]
            faded = status in (Status.UNVISITED, Status.PRUNED)
            text.setBrush(palette.placeholderText() if faded else palette.text())

    # Turn expanding every node on or off, turning it off folds all expanded nodes
    def set_expand_all(self, expand: bool) -> None:
        self.expand_all = expand
        if expand or self._layout is None:
            return
        for node in list(self._expanded):
            self._expanded.remove(node)
            self._redraw_node(node)

    # Whether a tree is drawn
    def has_tree(self) -> bool:
        return self._layout is not None

    # Whether the game of the drawn tree has a picture of its positions, so its nodes can be expanded
    def has_pictures(self) -> bool:
        return self.has_tree() and self.node_picture is not None and self.node_picture(()) is not None

    # Whether the drawn tree is small enough for expand_all
    def fits_expand_all(self) -> bool:
        return self.has_tree() and len(self._layout.nodes) <= MAX_EXPANDED_NODES

    # Whether expand_all is on and applies to the tree that is drawn
    def _expands_all(self) -> bool:
        return self.expand_all and self.has_pictures() and self.fits_expand_all()

    # Remove everything drawn, used when there is no tree to show
    def clear_tree(self) -> None:
        self._clear_scene()
        self._layout = None
        self._last_draw = None
        self._expanded.clear()

    # Remove all items from the scene, the tree is built again after it
    def _clear_scene(self) -> None:
        self.scene().clear()
        self._edges.clear()
        self._labels.clear()
        self._shapes.clear()
        self._values.clear()
        self._value_patches.clear()
        self._pictures.clear()
        self._looks.clear()
        self._bounds = []

    # Zoom in on the tree
    def zoom_in(self) -> None:
        self._zoom_by(ZOOM_STEP)

    # Zoom out on the tree
    def zoom_out(self) -> None:
        self._zoom_by(1 / ZOOM_STEP)

    # Fit the tree to the window and keep it fitted when the window changes size
    def fit_to_window(self) -> None:
        self._follows_window = True
        self._fit()

    # Called by Qt whenever the view changes size, the tree is fitted again unless zoomed by hand
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        if self._follows_window:
            self._fit()
        else:
            self._set_scroll_area()

    # Called by Qt for the mouse wheel, Ctrl + wheel zooms, the wheel alone scrolls as usual
    def wheelEvent(self, event: QWheelEvent) -> None:
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self._zoom_by(ZOOM_STEP if event.angleDelta().y() > 0 else 1 / ZOOM_STEP)
        else:
            super().wheelEvent(event)

    # Called by Qt when the system colours change, the whole tree is built again in the new colours
    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() is QEvent.Type.PaletteChange:
            self._rebuild()

    # Called by Qt for a double click, it expands a reached node with a picture or folds it back
    # Only that node is drawn again, so it is quick also in a large tree
    # With expand_all every node is expanded already, a double click does nothing
    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        event.accept()
        node = self._node_at(event.position().toPoint())
        if node is None or self._expands_all():
            return
        if node in self._expanded:
            self._expanded.remove(node)
        elif self._can_expand(node):
            self._expanded.add(node)
        else:
            return
        self._redraw_node(node)
        self._update(*self._last_draw)

    # Whether a node can be expanded: the game has a picture of it and the search has reached it
    def _can_expand(self, node: NodeId) -> bool:
        look = self._looks.get(node)
        if look is None or look[0] in NOT_REACHED or self.node_picture is None:
            return False
        return self.node_picture(node) is not None

    # Build the same tree again and give it the look of the last step
    def _rebuild(self) -> None:
        if self._layout is None or self._last_draw is None:
            return
        self._build(self._layout)
        self._update(*self._last_draw)

    # Called by Qt for events in the visible area, a tooltip event over a node shows its bubble
    def viewportEvent(self, event: QEvent) -> bool:
        if event.type() is not QEvent.Type.ToolTip or self.node_tooltip is None:
            return super().viewportEvent(event)
        node = self._node_at(event.pos())
        text = self.node_tooltip(node) if node is not None else ""
        if text:
            QToolTip.showText(event.globalPos(), text, self.viewport())
        else:
            QToolTip.hideText()
        return True

    # Id of the node under a point of the visible area, None if there is none
    # The value text lies on top of the node, so the items under the point are searched for the shape
    def _node_at(self, point: QPoint) -> NodeId | None:
        for item in self.items(point):
            node = item.data(NODE_KEY)
            if node is not None:
                return node
        return None

    # Change the zoom by factor, within MIN_HAND_ZOOM and MAX_HAND_ZOOM
    def _zoom_by(self, factor: float) -> None:
        current = self.transform().m11()
        target = max(MIN_HAND_ZOOM, min(current * factor, MAX_HAND_ZOOM))
        self._follows_window = False
        self.scale(target / current, target / current)
        self._set_scroll_area()

    # Zoom so the whole tree fills the view, within MIN_ZOOM and MAX_ZOOM
    def _fit(self) -> None:
        self._set_scroll_area()
        tree = self.scene().sceneRect()
        view = self.viewport().rect()
        if tree.isEmpty() or view.isEmpty():
            return
        zoom = min(view.width() / tree.width(), view.height() / tree.height())
        zoom = max(MIN_ZOOM, min(zoom, MAX_ZOOM))
        self.resetTransform()
        self.scale(zoom, zoom)
        self.centerOn(tree.center())

    # Area the view can scroll over, the tree alone while it is fitted to the window
    # Zoomed by hand it gets half of the visible area on every side, so any node can be scrolled to the middle
    # The point in the middle of the view stays where it was
    def _set_scroll_area(self) -> None:
        tree = self.scene().sceneRect()
        if self._follows_window:
            self.setSceneRect(tree)
            return
        middle = self.mapToScene(self.viewport().rect().center())
        zoom = self.transform().m11()
        dx = self.viewport().width() / 2 / zoom
        dy = self.viewport().height() / 2 / zoom
        self.setSceneRect(tree.adjusted(-dx, -dy, dx, dy))
        self.centerOn(middle)

    # Half of the width of a node as drawn, an expanded node is larger
    def _half_size(self, node: NodeId) -> float:
        if node in self._expanded:
            return PICTURE_SIZE / 2 + FRAME_MARGIN
        return NODE_SIZE / 2

    # Whether a node with this status is left out of the drawing
    def _is_hidden(self, status: Status) -> bool:
        return self.hide_unvisited and status is Status.UNVISITED

    # Area of the whole tree in scene pixels, with TREE_MARGIN around it
    def _tree_rect(self, layout: Layout) -> QRectF:
        width = (layout.width - 1) * X_SPACING * NODE_SIZE
        height = layout.depth * Y_SPACING * NODE_SIZE
        return QRectF(-TREE_MARGIN, -TREE_MARGIN, width + 2 * TREE_MARGIN, height + 2 * TREE_MARGIN)

    # Centre of a node in scene pixels
    def _position(self, layout: Layout, node: NodeId) -> QPointF:
        layout_node = layout.nodes[node]
        return QPointF(layout_node.x * X_SPACING * NODE_SIZE, layout_node.y * Y_SPACING * NODE_SIZE)

    # Outline of a node or an edge
    def _pen(self, status: Status, on_line: bool) -> QPen:
        palette = self.palette()
        if on_line:
            return QPen(QColor(OPTIMAL_LINE_COLOR), LINE_WIDTH * 2)
        if status in (Status.ACTIVE, Status.ON_PATH):
            return QPen(palette.highlight().color(), LINE_WIDTH * 2)
        if status is Status.DONE:
            return QPen(palette.text().color(), LINE_WIDTH)
        if status is Status.PRUNED:
            return QPen(palette.placeholderText().color(), LINE_WIDTH, Qt.PenStyle.DotLine)
        return QPen(palette.placeholderText().color(), LINE_WIDTH)

    # Fill of a node
    def _brush(self, status: Status, on_line: bool) -> QBrush:
        palette = self.palette()
        if on_line:
            color = QColor(OPTIMAL_LINE_COLOR)
            color.setAlpha(PATH_FILL_ALPHA)
            return QBrush(color)
        if status is Status.ACTIVE:
            return palette.highlight()
        if status is Status.ON_PATH:
            color = QColor(palette.highlight().color())
            color.setAlpha(PATH_FILL_ALPHA)
            return QBrush(color)
        return palette.base()

    # Empty value text inside a node, _restyle fills and centres it
    def _add_value(self, shape: QGraphicsItem) -> QGraphicsSimpleTextItem:
        font = QFont()
        font.setPixelSize(int(NODE_SIZE * 0.4))
        font.setBold(True)
        item = QGraphicsSimpleTextItem(shape)
        item.setFont(font)
        return item

    # Empty patch of the background for the value of an expanded node, _restyle sizes it to the value
    def _add_patch(self, shape: QGraphicsItem) -> QGraphicsRectItem:
        patch = QGraphicsRectItem(shape)
        patch.setPen(QPen(Qt.PenStyle.NoPen))
        patch.setBrush(self.palette().base())
        return patch

    # Move label centred on point, on a patch of the background that hides the edge under it
    # The text is a child of the patch, _restyle colours it
    def _add_label(self, point: QPointF, text: str) -> QGraphicsRectItem:
        font = QFont()
        font.setPixelSize(int(NODE_SIZE * LABEL_TEXT_SIZE))
        metrics = QFontMetricsF(font)
        width = metrics.horizontalAdvance(text) + 2 * LABEL_PADDING
        height = metrics.height()
        patch = self.scene().addRect(
            QRectF(point.x() - width / 2, point.y() - height / 2, width, height),
            QPen(Qt.PenStyle.NoPen),
            self.palette().base(),
        )
        item = QGraphicsSimpleTextItem(text, patch)
        item.setFont(font)
        item.setPos(patch.rect().x() + LABEL_PADDING, patch.rect().y())
        return patch

    # α above β, to the upper right of a node
    def _add_bounds(self, node: NodeId, alpha: float, beta: float) -> QGraphicsSimpleTextItem:
        font = QFont()
        font.setPixelSize(int(NODE_SIZE * BOUNDS_TEXT_SIZE))
        item = self.scene().addSimpleText(f"α = {number_text(alpha)}\nβ = {number_text(beta)}", font)
        item.setBrush(self.palette().text())
        center = self._shapes[node].boundingRect().center()
        half = self._half_size(node)
        item.setPos(center.x() + half + NODE_SIZE * 0.05, center.y() - half - NODE_SIZE * 0.15)
        return item

    # Frame of an expanded node with the picture of its position inside, the picture becomes its child
    # A MAX node keeps sharp corners and a MIN node gets round ones, like the square and the circle
    def _add_frame(self, center: QPointF, is_max: bool, picture: QGraphicsItem) -> QAbstractGraphicsShapeItem:
        half = PICTURE_SIZE / 2 + FRAME_MARGIN
        radius = 0 if is_max else FRAME_RADIUS
        path = QPainterPath()
        path.addRoundedRect(QRectF(center.x() - half, center.y() - half, 2 * half, 2 * half), radius, radius)
        frame = self.scene().addPath(path)
        bounds = picture.boundingRect()
        picture.setParentItem(frame)
        picture.setScale(PICTURE_SIZE / max(bounds.width(), bounds.height()))
        picture.setPos(center.x() - PICTURE_SIZE / 2, center.y() - PICTURE_SIZE / 2)
        return frame


# Status of every node in the layout, everything below a pruned node counts as pruned too
def _statuses(layout: Layout, snapshot: Snapshot) -> dict[NodeId, Status]:
    statuses: dict[NodeId, Status] = {}

    # Walk from the root down, pruned is passed on to the children
    def visit(node: NodeId, under_pruned: bool) -> None:
        node_state = snapshot.nodes.get(node)
        status = node_state.status if node_state is not None else Status.UNVISITED
        if under_pruned:
            status = Status.PRUNED
        statuses[node] = status
        for child in layout.nodes[node].children:
            visit(child, status is Status.PRUNED)

    visit((), False)
    return statuses


# Text in the middle of a node, a bound gets ≤ or ≥, a node without a value stays empty
def _value_text(node_state: NodeState | None) -> str:
    if node_state is None or node_state.value is None:
        return ""
    return value_text(node_state.value, node_state.kind)
