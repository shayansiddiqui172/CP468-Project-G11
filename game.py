"""Shared game environment for CP468 Project 1 (Person A).

Every agent (Minimax, Alpha-Beta, Expectiminimax, Gemini, ...) talks to the game
ONLY through GameState. Do not change these method names without telling the team.

Game: tic-tac-toe style, two players X and O on an n x n board. A player wins by
getting `k` marks in a row (horizontal, vertical or diagonal).
Default k: 3 on a 3x3 board, 4 on bigger boards (agree on this as a team).

A move is a (row, col) tuple, 0-indexed. States are immutable: apply() returns a NEW state.
"""

EMPTY = "."
PLAYERS = ("X", "O")


def default_win_length(n):
    """3 in a row on 3x3 (or smaller); 4 in a row on larger boards."""
    return 3 if n <= 3 else 4


class GameState:
    __slots__ = ("n", "k", "board", "to_move", "last_move", "_winner")

    def __init__(self, n=3, k=None, board=None, to_move="X", last_move=None, winner=None):
        if n < 3:
            raise ValueError("board size must be at least 3")
        self.n = n
        self.k = k if k is not None else default_win_length(n)
        if self.k > n:
            raise ValueError("win length cannot be larger than the board size")
        self.board = board if board is not None else (EMPTY,) * (n * n)  # flat, row-major
        self.to_move = to_move
        self.last_move = last_move
        self._winner = winner

    # ---------- reading the state ----------
    def cell(self, row, col):
        return self.board[row * self.n + col]

    def legal_moves(self):
        """All empty squares as (row, col), in row-major order (deterministic)."""
        if self.is_terminal():
            return []
        n = self.n
        return [(i // n, i % n) for i, c in enumerate(self.board) if c == EMPTY]

    def winner(self):
        """'X', 'O', or None (no winner yet, or a draw)."""
        return self._winner

    def is_draw(self):
        return self._winner is None and EMPTY not in self.board

    def is_terminal(self):
        return self._winner is not None or EMPTY not in self.board

    def utility(self, player):
        """Terminal utility from `player`'s point of view: +1 win, -1 loss, 0 draw.
        Returns 0 for a non-terminal state (use your own heuristic if you cut off early)."""
        if self._winner is None:
            return 0
        return 1 if self._winner == player else -1

    def other(self, player=None):
        player = player or self.to_move
        return "O" if player == "X" else "X"

    # ---------- making moves ----------
    def apply(self, move):
        """Return the NEW state after the player to move plays `move`. Raises ValueError if illegal."""
        row, col = move
        if self.is_terminal():
            raise ValueError("game is already over")
        if not (0 <= row < self.n and 0 <= col < self.n):
            raise ValueError(f"move {move} is off the board")
        idx = row * self.n + col
        if self.board[idx] != EMPTY:
            raise ValueError(f"square {move} is already taken")
        board = self.board[:idx] + (self.to_move,) + self.board[idx + 1:]
        winner = self.to_move if self._makes_line(board, row, col, self.to_move) else None
        return GameState(self.n, self.k, board, self.other(), move, winner)

    def _makes_line(self, board, row, col, player):
        n, k = self.n, self.k
        for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
            count = 1
            for sign in (1, -1):
                r, c = row + sign * dr, col + sign * dc
                while 0 <= r < n and 0 <= c < n and board[r * n + c] == player:
                    count += 1
                    r += sign * dr
                    c += sign * dc
            if count >= k:
                return True
        return False

    # ---------- chance variant (used by Expectiminimax) ----------
    def chance_outcomes(self, move, slip=0.2):
        """Agreed chance rule: with probability `slip` the mark lands on a uniformly random
        legal square instead of the chosen one (which may still be the chosen square);
        otherwise it lands where the player chose.

        Returns a list of (probability, next_state). Probabilities sum to 1.
        With slip=0 this is the ordinary deterministic game."""
        legal = self.legal_moves()
        if move not in legal:
            raise ValueError(f"move {move} is not legal")
        if slip <= 0:
            return [(1.0, self.apply(move))]
        share = slip / len(legal)
        outcomes = []
        for sq in legal:
            p = share + ((1 - slip) if sq == move else 0.0)
            outcomes.append((p, self.apply(sq)))
        return outcomes

    # ---------- misc ----------
    def key(self):
        """Hashable key (board + player to move) - handy for transposition tables."""
        return (self.board, self.to_move)

    def __eq__(self, other):
        return isinstance(other, GameState) and self.key() == other.key() and self.k == other.k

    def __hash__(self):
        return hash(self.key())

    def __str__(self):
        n = self.n
        header = "    " + " ".join(f"{c + 1:>2}" for c in range(n))
        lines = [header]
        for r in range(n):
            lines.append(f"{r + 1:>2}  " + " ".join(f"{self.cell(r, c):>2}" for c in range(n)))
        return "\n".join(lines)
