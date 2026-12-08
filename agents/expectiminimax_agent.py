"""Expectiminimax agent (Person C).

The chance variant: with probability `slip` the mark lands on a uniformly random
legal square, otherwise on the chosen square (same rule as GameState.chance_outcomes).
So every move is followed by a CHANCE node:

    MAX node (our turn)   -> pick the move whose chance node is highest
    MIN node (their turn) -> pick the move whose chance node is lowest
    CHANCE node           -> sum of  probability(square) * value(board after that square)

Pseudocode:

    value(state, depth):
        if state is terminal:   return +1 (we won), -1 (we lost) or 0 (draw)
        if depth == 0:          return heuristic(state)
        for each legal square s:    v[s] = value(state.apply(s), depth - 1)
        for each legal move m:      chance[m] = sum over s of P(s | m) * v[s]
        return max(chance) on our turn, otherwise min(chance)

    P(s | m) = slip / (number of legal squares), plus (1 - slip) if s == m

Optimizations:
  * Every move at a node has the same possible landing squares, only the
    probabilities differ. So each child is valued once and shared by all chance
    nodes, and a chance node costs O(1) once the sum of the v[s] is known.
  * A transposition table: the same board reached by a different move order is
    searched only once. The table is cleared before every move, so the node count
    and time of each move can be compared fairly.
  * On boards bigger than 3x3 the search stops after `max_depth` moves and uses a
    heuristic.

Node counting: nodes_evaluated = states actually searched (max, min and leaf nodes,
not table hits) plus chance nodes. With slip = 0 there are no chance nodes and the
search is plain minimax.
"""
from functools import lru_cache

from agents.base import Agent
# One depth setting for Minimax, Alpha-Beta and Expectiminimax, so matches on
# boards bigger than 3x3 compare agents that look equally far ahead.
from agents.search_common import AUTO, AUTO_DEPTH_BIG_BOARD
from game import EMPTY


@lru_cache(maxsize=None)
def winning_lines(n, k):
    """Every run of k squares (as flat board indexes) in which a player could win."""
    lines = []
    for r in range(n):
        for c in range(n):
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                end_r, end_c = r + dr * (k - 1), c + dc * (k - 1)
                if 0 <= end_r < n and 0 <= end_c < n:
                    lines.append(tuple((r + dr * i) * n + (c + dc * i) for i in range(k)))
    return tuple(lines)


def heuristic(state, player, slip):
    """Estimate of an unfinished position for `player`, strictly between -1 and +1.

    1. If the side to move needs one more mark to win, it will probably win now.
    2. Otherwise count the lines still open to only one side; a line with more
       marks in it is worth 10 times more.
    """
    mover = state.to_move
    score = 0
    for line in winning_lines(state.n, state.k):
        marks = [state.board[i] for i in line]
        empty = marks.count(EMPTY)
        mine = marks.count(player)
        theirs = len(marks) - empty - mine
        if empty == 1 and (mine if mover == player else theirs) == state.k - 1:
            threat = 0.9 * (1 - slip)
            return threat if mover == player else -threat
        if mine and not theirs:
            score += 10 ** (mine - 1)
        elif theirs and not mine:
            score -= 10 ** (theirs - 1)
    return 0.5 * score / (abs(score) + 10)


class ExpectiminimaxAgent(Agent):
    name = "expectiminimax"

    def __init__(self, slip=0.2, max_depth=AUTO, use_cache=True):
        """slip      -- chance the agent assumes a move slips; use the game's value
        max_depth -- moves to look ahead; None = to the end of the game;
                     "auto" = to the end on 3x3, AUTO_DEPTH_BIG_BOARD otherwise
        use_cache -- turn the transposition table off to measure what it saves
        """
        super().__init__()
        if not 0 <= slip <= 1:
            raise ValueError("slip must be between 0 and 1")
        if max_depth not in (AUTO, None) and max_depth < 1:
            raise ValueError("max_depth must be at least 1")
        self.slip = slip
        self.max_depth = max_depth
        self.use_cache = use_cache
        self.chance_nodes = 0      # chance nodes in the last search
        self.move_values = {}      # move -> expected value, from the last search
        self.table_size = 0        # boards held in the transposition table after the last search
        self._cache = {}
        self._me = None

    def choose_move(self, state):
        self.begin_move()
        if state.is_terminal():
            raise ValueError("game is already over")
        self.chance_nodes = 0
        self._cache = {}
        self._me = state.to_move
        depth = self.max_depth
        if depth == AUTO:
            depth = None if state.n <= 3 else AUTO_DEPTH_BIG_BOARD

        self.nodes_evaluated += 1                      # the root MAX node
        self.move_values = self._chance_values(state, depth)
        self.table_size = len(self._cache)
        # Ties go to the first move in row-major order, so results are repeatable.
        best = max(self.move_values.values())
        return next(m for m, v in self.move_values.items() if v >= best - 1e-12)

    def _value(self, state, depth):
        """Value of a MAX, MIN or leaf node, from our point of view."""
        key = (state.board, state.to_move, depth)
        if self.use_cache and key in self._cache:
            return self._cache[key]
        self.nodes_evaluated += 1

        if state.is_terminal():
            value = state.utility(self._me)
        elif depth == 0:
            value = heuristic(state, self._me, self.slip)
        else:
            values = self._chance_values(state, depth).values()
            value = max(values) if state.to_move == self._me else min(values)

        if self.use_cache:
            self._cache[key] = value
        return value

    def _chance_values(self, state, depth):
        """The value of the chance node behind each legal move of `state`."""
        moves = state.legal_moves()
        child_depth = None if depth is None else depth - 1
        landed = {sq: self._value(state.apply(sq), child_depth) for sq in moves}
        if self.slip == 0:
            return landed          # no chance nodes: the mark lands where chosen

        self.nodes_evaluated += len(moves)
        self.chance_nodes += len(moves)
        # sum_s P(s|m) * v[s]  =  slip * average(v)  +  (1 - slip) * v[m]
        slipped = self.slip * sum(landed.values()) / len(moves)
        return {m: slipped + (1 - self.slip) * landed[m] for m in moves}
