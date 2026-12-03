"""Alpha-Beta pruning agent (Person B). Returns the same value as Minimax but visits fewer nodes.

Pseudocode (alpha = best value MAX can already guarantee, beta = best value MIN can guarantee):

    alphabeta(state, depth, alpha, beta):
        if state is terminal:    return +1 / -1 / 0
        if depth == 0:           return heuristic(state)
        if it is the agent's turn (MAX):
            v = -inf
            for each legal move m:
                v = max(v, alphabeta(state.apply(m), depth - 1, alpha, beta))
                alpha = max(alpha, v)
                if alpha >= beta: break          # MIN above would never allow this: PRUNE the rest
            return v
        else (MIN):
            v = +inf
            for each legal move m:
                v = min(v, alphabeta(state.apply(m), depth - 1, alpha, beta))
                beta = min(beta, v)
                if alpha >= beta: break          # MAX above already has something better: PRUNE
            return v

At the root a child's value is only exact when it beats the best move so far, but that is all
that is needed to pick the best move. Without move ordering the chosen move is identical to
Minimax's; with ordering the move can differ only between moves of EQUAL value.

Options:
  max_depth  -- same meaning as in MinimaxAgent (None = to the end, "auto" = end on 3x3, 3 plies after)
  ordering   -- True: try squares nearest the centre first (usually prunes far more). Default False so
                the plain Minimax vs Alpha-Beta comparison is clean; the experiments report both.
  trace_depth-- how many levels of the tree to record for the pruned-branches picture (--show-trace).
                0 turns recording off (the recording costs almost nothing, but benchmarks can skip it).
"""
from agents.base import Agent
from agents.search_common import AUTO, check_depth, heuristic, order_moves, resolve_depth
from prune_trace import PruneTrace

INF = float("inf")


class AlphaBetaAgent(Agent):
    name = "alphabeta"

    def __init__(self, max_depth=AUTO, ordering=False, trace_depth=2):
        super().__init__()
        check_depth(max_depth)
        self.max_depth = max_depth
        self.ordering = ordering
        self.trace_depth = trace_depth
        self.move_values = {}     # move -> value found (exact for the best move, a bound for the rest)
        self.pruned_cutoffs = 0   # number of times the search broke out of a loop in the last move
        self._me = None
        self._trace = None

    def choose_move(self, state):
        self.begin_move()
        if state.is_terminal():
            raise ValueError("game is already over")
        self.pruned_cutoffs = 0
        self._me = state.to_move
        depth = resolve_depth(self.max_depth, state)
        trace = PruneTrace(self.trace_depth) if self.trace_depth else None
        self._trace = trace

        self.nodes_evaluated += 1                      # the root
        moves = state.legal_moves()
        if self.ordering:
            moves = order_moves(state, moves)
        child_depth = None if depth is None else depth - 1

        alpha, best_move = -INF, None
        self.move_values = {}
        for m in moves:
            node = trace.open(trace.root, m, alpha, INF) if trace else None
            value = self._search(state.apply(m), child_depth, alpha, INF, node)
            if trace:
                trace.close(node, value)
            self.move_values[m] = value
            if value > alpha:                          # strictly better: first best move wins ties
                alpha, best_move = value, m
        if trace:
            trace.close(trace.root, alpha)
        self.trace = trace                             # the UI prints it with --show-trace
        return best_move

    def _search(self, state, depth, alpha, beta, node):
        self.nodes_evaluated += 1
        if state.is_terminal():
            return state.utility(self._me)
        if depth == 0:
            return heuristic(state, self._me)

        child_depth = None if depth is None else depth - 1
        moves = state.legal_moves()
        if self.ordering:
            moves = order_moves(state, moves)
        maximizing = state.to_move == self._me
        value = -INF if maximizing else INF

        for i, m in enumerate(moves):
            child = self._trace.open(node, m, alpha, beta) if node is not None else None
            v = self._search(state.apply(m), child_depth, alpha, beta, child)
            if node is not None:
                self._trace.close(child, v)
            if maximizing:
                value = max(value, v)
                alpha = max(alpha, value)
            else:
                value = min(value, v)
                beta = min(beta, value)
            if alpha >= beta:
                self.pruned_cutoffs += 1
                if node is not None:
                    self._trace.cut(node, moves[i + 1:], alpha, beta)
                break
        return value
