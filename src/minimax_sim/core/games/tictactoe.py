"""
Tic-tac-toe on a 3x3 board.

The board is a tuple of 9 cells, row by row from the top left corner:

    0 1 2
    3 4 5
    6 7 8

A cell holds "X", "O" or "" when it is empty.
X always starts and is MAX, O is MIN. Who is on the move follows from the board,
so a position where O moves is the same game seen from the other player.
A move is the index of the empty cell to play.

The board can be turned and mirrored in 8 ways, the symmetries of the square.
A position turned or mirrored has the same value, so the search can merge such moves.
"""

from collections.abc import Sequence

from minimax_sim import texts

# Game state, the 9 cells row by row
type Board = tuple[str, ...]

# Board without any mark
EMPTY_BOARD: Board = ("",) * 9

# Rows, columns and both diagonals
LINES = (
    (0, 1, 2), (3, 4, 5), (6, 7, 8),
    (0, 3, 6), (1, 4, 7), (2, 5, 8),
    (0, 4, 8), (2, 4, 6),
)

# Value of a win, always higher than any value of the heuristic
WIN_VALUE = 10

# Cell that moves into each place when the board is turned a quarter clockwise
ROTATE = (6, 3, 0, 7, 4, 1, 8, 5, 2)

# Cell that moves into each place when the board is mirrored left to right
MIRROR = (2, 1, 0, 5, 4, 3, 8, 7, 6)


# The 8 symmetries of the square in the same form, four quarter turns and each of them mirrored
def _symmetries() -> tuple[tuple[int, ...], ...]:
    result = []
    turned = tuple(range(9))
    for _ in range(4):
        result.append(turned)
        result.append(tuple(turned[cell] for cell in MIRROR))
        turned = tuple(turned[cell] for cell in ROTATE)
    return tuple(result)


SYMMETRIES = _symmetries()


# Board from text, 9 characters row by row, "." is an empty cell, spaces are ignored
#   board_from_text("X.. .O. ..X")
def board_from_text(text: str) -> Board:
    return tuple("" if char == "." else char for char in text.replace(" ", ""))


# Every mark that fills a whole line, two of them only in an impossible position
def _winners(board: Board) -> set[str]:
    return {board[a] for a, b, c in LINES if board[a] and board[a] == board[b] == board[c]}


# Mark that fills a whole line, None if nobody has won
def winner(board: Board) -> str | None:
    marks = _winners(board)
    return marks.pop() if marks else None


# One board for all positions that differ only by a turn or a mirror, the smallest of the 8
def canonical(board: Board) -> Board:
    return min(tuple(board[cell] for cell in symmetry) for symmetry in SYMMETRIES)


# Rules of tic-tac-toe, the search can start from any valid position
#   prefer_fast      a faster win is worth more, each empty cell left adds 1 to WIN_VALUE
#   merge_symmetric  of the moves that lead to the same position turned or mirrored only the first is played
class TicTacToe:
    # The starting position must be reachable in a real game
    def __init__(self, board: Sequence[str] = EMPTY_BOARD, prefer_fast: bool = True, merge_symmetric: bool = False) -> None:
        board = tuple(board)
        x_count, o_count = board.count("X"), board.count("O")
        if len(board) != 9 or x_count + o_count + board.count("") != 9:
            raise ValueError(texts.TTT_BAD_BOARD)
        if x_count - o_count not in (0, 1):
            raise ValueError(texts.TTT_BAD_COUNTS.format(x=x_count, o=o_count))

        # The game ends with the winning move, the winner made the last one
        winners = _winners(board)
        if len(winners) == 2:
            raise ValueError(texts.TTT_TWO_WINNERS)
        if (winners == {"X"} and x_count == o_count) or (winners == {"O"} and x_count > o_count):
            raise ValueError(texts.TTT_MOVE_AFTER_WIN)
        self.board = board
        self.prefer_fast = prefer_fast
        self.merge_symmetric = merge_symmetric

    # The position the game was created with
    def initial_state(self) -> Board:
        return self.board

    # X moves when both players have the same number of marks
    def is_max_turn(self, state: Board) -> bool:
        return state.count("X") == state.count("O")

    # Empty cells from the top left corner
    # With merge_symmetric a move is left out when an earlier one leads to the same position turned or mirrored
    # Both positions have the same value, so the value of the node does not change
    def moves(self, state: Board) -> list[int]:
        cells = [cell for cell in range(9) if not state[cell]]
        if not self.merge_symmetric:
            return cells
        seen = set()
        kept = []
        for cell in cells:
            position = canonical(self.apply(state, cell))
            if position not in seen:
                seen.add(position)
                kept.append(cell)
        return kept

    # Board with the mark of the player on the move in the chosen cell
    def apply(self, state: Board, move: int) -> Board:
        mark = "X" if self.is_max_turn(state) else "O"
        return state[:move] + (mark,) + state[move + 1 :]

    # Somebody has won or the board is full
    def is_terminal(self, state: Board) -> bool:
        return winner(state) is not None or all(state)

    # Win for X is positive, win for O negative, draw 0, depth does not matter here
    def utility(self, state: Board, depth: int) -> float:
        mark = winner(state)
        if mark is None:
            return 0
        value = WIN_VALUE + (state.count("") if self.prefer_fast else 0)
        return value if mark == "X" else -value

    # Lines X can still fill minus lines O can still fill, between -8 and 8
    def evaluate(self, state: Board) -> float:
        open_for_x = sum(all(state[cell] != "O" for cell in line) for line in LINES)
        open_for_o = sum(all(state[cell] != "X" for cell in line) for line in LINES)
        return open_for_x - open_for_o

    # Cell name, columns a to c from the left, rows 1 to 3 from the top
    def move_label(self, move: int) -> str:
        return "abc"[move % 3] + str(move // 3 + 1)
