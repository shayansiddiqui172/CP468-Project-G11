import csv
import io
import os
import random
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from functools import lru_cache

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import experiments
from agents import make_agent
from agents.expectiminimax_agent import ExpectiminimaxAgent, heuristic
from agents.random_agent import RandomAgent
from game import GameState
from play import play_game


def play(state, moves):
    for m in moves:
        state = state.apply(m)
    return state


def reference_value(state, player, slip):
    """Slow, direct expectiminimax built only on GameState.chance_outcomes."""
    @lru_cache(maxsize=None)
    def value(s):
        if s.is_terminal():
            return s.utility(player)
        chances = [sum(p * value(child) for p, child in s.chance_outcomes(m, slip))
                   for m in s.legal_moves()]
        return max(chances) if s.to_move == player else min(chances)

    return {m: sum(p * value(child) for p, child in state.chance_outcomes(m, slip))
            for m in state.legal_moves()}


class ExpectiminimaxTests(unittest.TestCase):
    def test_matches_direct_version_using_chance_outcomes(self):
        for state in (GameState(3), play(GameState(3), [(1, 1), (0, 1), (2, 2)])):
            for slip in (0.0, 0.2, 0.5):
                agent = ExpectiminimaxAgent(slip=slip)
                agent.choose_move(state)
                expected = reference_value(state, state.to_move, slip)
                self.assertEqual(set(agent.move_values), set(expected))
                for move, value in expected.items():
                    self.assertAlmostEqual(agent.move_values[move], value, msg=f"{move} slip={slip}")

    def test_perfect_play_without_slip_is_a_draw(self):
        agent = ExpectiminimaxAgent(slip=0)
        agent.choose_move(GameState(3))
        self.assertEqual(max(agent.move_values.values()), 0)
        r = play_game(ExpectiminimaxAgent(slip=0), ExpectiminimaxAgent(slip=0))
        self.assertIsNone(r["winner"])

    def test_takes_a_win_and_blocks_a_loss(self):
        win = play(GameState(3), [(0, 0), (1, 0), (0, 1), (1, 1)])
        block = play(GameState(3), [(0, 0), (1, 1), (0, 1)])
        for slip in (0.0, 0.2):
            self.assertEqual(ExpectiminimaxAgent(slip=slip).choose_move(win), (0, 2))
            self.assertEqual(ExpectiminimaxAgent(slip=slip).choose_move(block), (0, 2))

    def test_never_loses_to_random_without_slip(self):
        for seed in range(20):
            r = play_game(RandomAgent(seed), ExpectiminimaxAgent(slip=0))
            self.assertNotEqual(r["winner"], "X")

    def test_cache_changes_node_count_but_not_values(self):
        state = play(GameState(3), [(1, 1), (0, 0)])
        with_cache = ExpectiminimaxAgent()
        without = ExpectiminimaxAgent(use_cache=False)
        self.assertEqual(with_cache.choose_move(state), without.choose_move(state))
        for move in with_cache.move_values:
            self.assertAlmostEqual(with_cache.move_values[move], without.move_values[move])
        self.assertLess(with_cache.nodes_evaluated, without.nodes_evaluated)

    def test_node_counts(self):
        # an endgame with two empty squares, small enough to search completely
        state = play(GameState(3), [(0, 0), (0, 1), (0, 2), (1, 1), (1, 0), (1, 2), (2, 1)])
        plain, chance = ExpectiminimaxAgent(slip=0), ExpectiminimaxAgent(slip=0.2)
        plain.choose_move(state)
        chance.choose_move(state)
        self.assertEqual(plain.chance_nodes, 0)
        self.assertGreater(chance.chance_nodes, 0)
        self.assertEqual(chance.nodes_evaluated, plain.nodes_evaluated + chance.chance_nodes)
        first = chance.nodes_evaluated
        chance.choose_move(state)
        self.assertEqual(chance.nodes_evaluated, first)   # counts do not carry over

    def test_5x5_uses_depth_limit_and_returns_legal_move(self):
        agent = make_agent("expectiminimax")
        state = GameState(5)
        self.assertIn(agent.choose_move(state), state.legal_moves())
        self.assertLess(agent.nodes_evaluated, 30000)

    def test_5x5_looks_as_far_ahead_as_minimax(self):
        state = play(GameState(5), [(2, 2), (1, 1), (2, 1)])
        minimax = make_agent("minimax")
        uncached = ExpectiminimaxAgent(slip=0, use_cache=False)
        minimax.choose_move(state)
        uncached.choose_move(state)
        self.assertEqual(uncached.nodes_evaluated, minimax.nodes_evaluated)

    def test_main_tells_the_agent_the_slip_chance_of_the_game(self):
        import main
        self.assertEqual(main.build_agent("expectiminimax", 0.0).slip, 0.0)
        self.assertEqual(main.build_agent("expectiminimax", 0.3).slip, 0.3)
        self.assertEqual(main.build_agent("minimax", 0.3).name, "minimax")

    def test_heuristic_is_bounded_and_symmetric(self):
        rng = random.Random(1)
        for _ in range(200):
            state = GameState(5)
            for _ in range(rng.randrange(12)):
                if state.is_terminal():
                    break
                state = state.apply(rng.choice(state.legal_moves()))
            if state.is_terminal():
                continue
            x = heuristic(state, "X", 0.2)
            self.assertLess(abs(x), 1)
            self.assertAlmostEqual(x, -heuristic(state, "O", 0.2))


class HarnessTests(unittest.TestCase):
    def run_harness(self, folder):
        with redirect_stdout(io.StringIO()):
            experiments.main(["--agents", "expectiminimax", "random", "--sizes", "3",
                              "--slips", "0.2", "--games", "6", "--repeats", "1", "--out", folder])
        with open(os.path.join(folder, "games.csv")) as f:
            games = list(csv.DictReader(f))
        with open(os.path.join(folder, "summary.csv")) as f:
            return games, list(csv.DictReader(f))

    def test_same_seed_same_games_and_seats_alternate(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            games_a, summary = self.run_harness(a)
            games_b, _ = self.run_harness(b)

        def without_times(rows):
            return [{k: v for k, v in r.items() if not k.endswith("time_s")} for r in rows]

        self.assertEqual(without_times(games_a), without_times(games_b))
        self.assertEqual([g["x"] for g in games_a].count("random"), 3)
        for row in summary:
            self.assertEqual(int(row["wins"]) + int(row["losses"]) + int(row["draws"]), 6)

    def test_memory_option_writes_peak_memory_and_table_size(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()):
            experiments.main(["--agents", "expectiminimax", "alphabeta", "--sizes", "3", "--slips", "0",
                              "--games", "0", "--repeats", "1", "--memory", "--out", folder])
            with open(os.path.join(folder, "memory.csv")) as f:
                rows = {(r["agent"], r["position"]): r for r in csv.DictReader(f)}
        self.assertEqual(len(rows), 4)
        for row in rows.values():
            self.assertGreater(float(row["peak_kib"]), 0)
        # every board that can follow an empty 3x3 board is stored exactly once
        self.assertEqual(rows[("expectiminimax", "empty")]["table_entries"], "5477")
        self.assertEqual(rows[("alphabeta", "empty")]["table_entries"], "")

    def test_option_parsing(self):
        self.assertEqual(experiments.parse_options(["a:max_depth=3", "a:use_cache=false", "b:x=none"]),
                         {"a": {"max_depth": 3, "use_cache": False}, "b": {"x": None}})

    def test_benchmark_positions_are_unfinished(self):
        for n, positions in experiments.POSITIONS.items():
            for moves in positions.values():
                self.assertFalse(play(GameState(n), moves).is_terminal())


if __name__ == "__main__":
    unittest.main()
