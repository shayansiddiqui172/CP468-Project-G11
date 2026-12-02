"""Baseline agent: plays a random legal move. Useful as an opponent and for testing."""
import random

from agents.base import Agent


class RandomAgent(Agent):
    name = "random"

    def __init__(self, seed=None):
        super().__init__()
        self.rng = random.Random(seed)

    def choose_move(self, state):
        self.begin_move()
        self.nodes_evaluated = 1
        return self.rng.choice(state.legal_moves())
