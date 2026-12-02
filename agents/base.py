"""Base class every agent must follow, so the game, the UI and Person C's test harness
can run any agent in any mode.

Rules for an agent (Persons B, C, D):
  * subclass Agent and implement choose_move(state) -> (row, col), a LEGAL move
  * add 1 to self.nodes_evaluated for every game-tree node you evaluate
    (reset it at the start of choose_move by calling self.begin_move())
  * optional: set self.trace = PruneTrace(...) so the UI can show pruned branches
"""
import time


class Agent:
    name = "agent"

    def __init__(self):
        self.nodes_evaluated = 0     # nodes in the last move's search
        self.last_time = 0.0         # seconds for the last move
        self.total_nodes = 0         # over the whole game
        self.total_time = 0.0
        self.moves_made = 0
        self.trace = None            # optional PruneTrace for Alpha-Beta

    def begin_move(self):
        self.nodes_evaluated = 0
        self.trace = None

    def choose_move(self, state):
        raise NotImplementedError

    def timed_choose(self, state):
        """Called by the game loop: runs choose_move and records time and node stats."""
        start = time.perf_counter()
        move = self.choose_move(state)
        self.last_time = time.perf_counter() - start
        self.total_time += self.last_time
        self.total_nodes += self.nodes_evaluated
        self.moves_made += 1
        return move

    def reset_game_stats(self):
        self.total_nodes = 0
        self.total_time = 0.0
        self.moves_made = 0
