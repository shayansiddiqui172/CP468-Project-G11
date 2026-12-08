"""The drawn trees must show the same values the agents compute."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import game_trees
from agents.expectiminimax_agent import ExpectiminimaxAgent
from agents.minimax_agent import MinimaxAgent


def count(node, kind):
    return (node.kind == kind) + sum(count(c, kind) for c in node.children)


class GameTreeTests(unittest.TestCase):
    def setUp(self):
        self.state = game_trees.position()

    def test_minimax_and_alphabeta_trees_match_the_agent(self):
        agent = MinimaxAgent()
        agent.choose_move(self.state)
        full = game_trees.minimax_tree(self.state, self.state.to_move)
        cut = game_trees.alphabeta_tree(self.state)
        self.assertEqual([c.value for c in full.children], list(agent.move_values.values()))
        self.assertEqual(full.value, cut.value)
        self.assertEqual(count(full, "pruned"), 0)
        self.assertGreater(count(cut, "pruned"), 0)

    def test_expectiminimax_tree_matches_the_agent(self):
        agent = ExpectiminimaxAgent(slip=0.2)
        agent.choose_move(self.state)
        tree = game_trees.expectiminimax_tree(self.state)
        for node, value in zip(tree.children, agent.move_values.values()):
            self.assertAlmostEqual(node.value, value)


if __name__ == "__main__":
    unittest.main()
