"""Minimax agent (Person B): plain, exhaustive adversarial search. No pruning, no caching.

This is the baseline that Alpha-Beta is compared against.

Pseudocode (the agent is MAX, the opponent is MIN; values are from the agent's point of view):

    minimax(state, depth):
        if state is terminal:    return +1 (agent won), -1 (agent lost) or 0 (draw)
        if depth == 0:           return heuristic(state)          # only when a limit is set
        if it is the agent's turn:
            return max over legal moves m of minimax(state.apply(m), depth - 1)
        else:
            return min over legal moves m of minimax(state.apply(m), depth - 1)

    choose_move(state):  the legal move whose child has the highest minimax value
                         (ties go to the first move in row-major order).

Depth: max_depth=None searches to the end of the game (exact, fine on 3x3).
"auto" (default) does that on 3x3 and looks AUTO_DEPTH_BIG_BOARD plies ahead on bigger boards,
using the heuristic at the cut-off, because a full 5x5 search would never finish.
"""
from agents.base import Agent
from agents.search_common import AUTO, check_depth, heuristic, resolve_depth


class MinimaxAgent(Agent):
    name = "minimax"

    def __init__(self, max_depth=AUTO):
        super().__init__()
        check_depth(max_depth)
        self.max_depth = max_depth
        self.move_values = {}     # move -> exact minimax value (from the last search)
        self._me = None

    def choose_move(self, state):
        self.begin_move()
        if state.is_terminal():
            raise ValueError("game is already over")
        self._me = state.to_move
        depth = resolve_depth(self.max_depth, state)

        self.nodes_evaluated += 1                      # the root
        child_depth = None if depth is None else depth - 1
        self.move_values = {m: self._search(state.apply(m), child_depth)
                            for m in state.legal_moves()}
        best = max(self.move_values.values())
        return next(m for m, v in self.move_values.items() if v == best)

    def _search(self, state, depth):
        self.nodes_evaluated += 1
        if state.is_terminal():
            return state.utility(self._me)
        if depth == 0:
            return heuristic(state, self._me)
        child_depth = None if depth is None else depth - 1
        values = (self._search(state.apply(m), child_depth) for m in state.legal_moves())
        return max(values) if state.to_move == self._me else min(values)
