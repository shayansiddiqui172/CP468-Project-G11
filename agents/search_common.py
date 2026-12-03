"""Pieces shared by MinimaxAgent and AlphaBetaAgent (Person B).

Keeping them in one place means both agents use the SAME depth limit, the SAME heuristic
and the SAME node counting, so the Minimax vs Alpha-Beta comparison is fair.

nodes_evaluated  =  number of calls to the recursive search function, i.e. every game state
                    the search visits (the root, max nodes, min nodes, terminal nodes and
                    depth-limit leaf nodes). Skipped (pruned) states are NOT counted.
"""
from functools import lru_cache

from game import EMPTY

AUTO = "auto"
AUTO_DEPTH_BIG_BOARD = 3   # plies searched on boards bigger than 3x3 (3x3 is searched to the end)


def resolve_depth(max_depth, state):
    """None = search to the end of the game. 'auto' = to the end on 3x3, a limit on bigger boards."""
    if max_depth == AUTO:
        return None if state.n <= 3 else AUTO_DEPTH_BIG_BOARD
    return max_depth


def check_depth(max_depth):
    if max_depth not in (AUTO, None) and max_depth < 1:
        raise ValueError("max_depth must be at least 1 (or None for a full search)")


@lru_cache(maxsize=None)
def winning_lines(n, k):
    """Every run of k squares (flat board indexes) in which a player could win."""
    lines = []
    for r in range(n):
        for c in range(n):
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                end_r, end_c = r + dr * (k - 1), c + dc * (k - 1)
                if 0 <= end_r < n and 0 <= end_c < n:
                    lines.append(tuple((r + dr * i) * n + (c + dc * i) for i in range(k)))
    return tuple(lines)


def heuristic(state, player):
    """Estimate of an UNFINISHED position for `player`, strictly between -0.5 and +0.5.

    (So it is always worse than a sure win (+1) and better than a sure loss (-1).)
    Every line that only one side can still complete is worth 10^(marks - 1) to that side.
    """
    score = 0
    for line in winning_lines(state.n, state.k):
        marks = [state.board[i] for i in line]
        mine = marks.count(player)
        theirs = len(marks) - marks.count(EMPTY) - mine
        if mine and not theirs:
            score += 10 ** (mine - 1)
        elif theirs and not mine:
            score -= 10 ** (theirs - 1)
    return 0.5 * score / (abs(score) + 10)


def order_moves(state, moves):
    """Move ordering: squares closest to the centre first (they sit on the most lines).
    Python's sort is stable, so ties stay in row-major order and results are repeatable."""
    mid = (state.n - 1) / 2
    return sorted(moves, key=lambda m: abs(m[0] - mid) + abs(m[1] - mid))
