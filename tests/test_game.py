import io
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.human_agent import HumanAgent
from agents.random_agent import RandomAgent
from game import GameState
from play import play_game
from prune_trace import PruneTrace, render_trace


def play(state, moves):
    for m in moves:
        state = state.apply(m)
    return state


class GameStateTests(unittest.TestCase):
    def test_new_game(self):
        s = GameState(3)
        self.assertEqual(len(s.legal_moves()), 9)
        self.assertEqual(s.to_move, "X")
        self.assertFalse(s.is_terminal())
        self.assertEqual(s.k, 3)
        self.assertEqual(GameState(5).k, 4)

    def test_immutable_apply(self):
        s = GameState(3)
        s2 = s.apply((0, 0))
        self.assertEqual(len(s.legal_moves()), 9)
        self.assertEqual(len(s2.legal_moves()), 8)
        self.assertEqual(s2.to_move, "O")

    def test_row_column_diagonal_wins(self):
        row = play(GameState(3), [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)])
        self.assertEqual(row.winner(), "X")
        col = play(GameState(3), [(0, 0), (0, 1), (1, 0), (1, 1), (2, 0)])
        self.assertEqual(col.winner(), "X")
        diag = play(GameState(3), [(0, 0), (0, 1), (1, 1), (0, 2), (2, 2)])
        self.assertEqual(diag.winner(), "X")
        anti = play(GameState(3), [(0, 2), (0, 0), (1, 1), (0, 1), (2, 0)])
        self.assertEqual(anti.winner(), "X")

    def test_o_can_win(self):
        s = play(GameState(3), [(0, 0), (1, 0), (0, 1), (1, 1), (2, 2), (1, 2)])
        self.assertEqual(s.winner(), "O")
        self.assertTrue(s.is_terminal())
        self.assertEqual(s.legal_moves(), [])

    def test_draw(self):
        # X O X / X O O / O X X  -> no line
        order = [(0, 0), (0, 1), (0, 2), (1, 1), (1, 0), (1, 2), (2, 1), (2, 0), (2, 2)]
        s = play(GameState(3), order)
        self.assertIsNone(s.winner())
        self.assertTrue(s.is_draw())
        self.assertTrue(s.is_terminal())
        self.assertEqual(s.utility("X"), 0)

    def test_utility(self):
        s = play(GameState(3), [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)])
        self.assertEqual(s.utility("X"), 1)
        self.assertEqual(s.utility("O"), -1)

    def test_illegal_moves(self):
        s = GameState(3).apply((1, 1))
        with self.assertRaises(ValueError):
            s.apply((1, 1))
        with self.assertRaises(ValueError):
            s.apply((3, 0))
        done = play(GameState(3), [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)])
        with self.assertRaises(ValueError):
            done.apply((2, 2))

    def test_5x5_needs_four(self):
        three = play(GameState(5), [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)])
        self.assertIsNone(three.winner())
        four = play(GameState(5), [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2), (2, 2), (0, 3)])
        self.assertEqual(four.winner(), "X")

    def test_5x5_diagonal_and_custom_win_length(self):
        s = play(GameState(5, k=5), [(0, 0), (0, 1), (1, 1), (0, 2), (2, 2), (0, 3), (3, 3), (4, 0), (4, 4)])
        self.assertEqual(s.winner(), "X")
        short = play(GameState(5, k=5), [(0, 0), (0, 1), (1, 1), (0, 2), (2, 2), (0, 3), (3, 3)])
        self.assertIsNone(short.winner())

    def test_win_with_last_move_in_the_middle_of_line(self):
        s = play(GameState(3), [(0, 0), (1, 0), (0, 2), (1, 1), (0, 1)])
        self.assertEqual(s.winner(), "X")

    def test_equality_and_hash(self):
        a = play(GameState(3), [(0, 0), (1, 1)])
        b = play(GameState(3), [(0, 0), (1, 1)])
        self.assertEqual(a, b)
        self.assertEqual(len({a, b}), 1)

    def test_chance_outcomes_sum_to_one(self):
        s = GameState(3)
        outcomes = s.chance_outcomes((1, 1), slip=0.2)
        self.assertEqual(len(outcomes), 9)
        self.assertAlmostEqual(sum(p for p, _ in outcomes), 1.0)
        intended = [p for p, st in outcomes if st.cell(1, 1) == "X"][0]
        self.assertAlmostEqual(intended, 0.8 + 0.2 / 9)
        det = s.chance_outcomes((1, 1), slip=0)
        self.assertEqual(len(det), 1)
        self.assertEqual(det[0][0], 1.0)

    def test_str_shows_board(self):
        text = str(GameState(3).apply((0, 0)))
        self.assertIn("X", text)


class GameLoopTests(unittest.TestCase):
    def test_random_vs_random_finishes_and_records_stats(self):
        for n in (3, 5):
            r = play_game(RandomAgent(1), RandomAgent(2), n=n, rng=random.Random(0))
            self.assertTrue(r["final_state"].is_terminal())
            self.assertGreater(r["x"]["nodes"], 0)

    def test_chance_variant_runs(self):
        r = play_game(RandomAgent(1), RandomAgent(2), n=3, slip=0.5, rng=random.Random(3))
        self.assertTrue(r["final_state"].is_terminal())

    def test_human_agent_retries_bad_input(self):
        inputs = iter(["abc", "9 9", "2 2"])
        messages = []
        human = HumanAgent(read=lambda prompt: next(inputs), say=messages.append)
        self.assertEqual(human.choose_move(GameState(3)), (1, 1))
        self.assertEqual(len(messages), 2)

    def test_human_cannot_take_taken_square(self):
        inputs = iter(["1 1", "1 2"])
        human = HumanAgent(read=lambda prompt: next(inputs), say=lambda m: None)
        state = GameState(3).apply((0, 0))
        self.assertEqual(human.choose_move(state), (0, 1))


class TraceTests(unittest.TestCase):
    def test_render_marks_pruned_branches(self):
        t = PruneTrace(max_depth=2)
        a = t.open(t.root, (0, 0), float("-inf"), float("inf"))
        b = t.open(a, (1, 1), 0, 1)
        t.close(b, 0)
        t.cut(a, [(2, 2), (2, 1)], 0, 0)
        t.close(a, 0)
        t.close(t.root, 0)
        text = render_trace(t)
        self.assertIn("[PRUNED]", text)
        self.assertIn("(3,3)", text)
        self.assertEqual(t.total_pruned(), 2)

    def test_too_deep_returns_none_and_is_safe(self):
        t = PruneTrace(max_depth=1)
        a = t.open(t.root, (0, 0))
        self.assertIsNone(t.open(a, (1, 1)))
        t.close(None, 5)
        t.cut(None, [(0, 0)])


if __name__ == "__main__":
    unittest.main()
