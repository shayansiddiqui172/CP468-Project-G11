import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.alphabeta_agent import AlphaBetaAgent
from agents.minimax_agent import MinimaxAgent
from agents.random_agent import RandomAgent
from game import GameState
from play import play_game
from prune_trace import render_trace


def play(state, moves):
    for m in moves:
        state = state.apply(m)
    return state


def random_positions(count, seed=1, min_plies=3, max_plies=7):
    """Unfinished 3x3 positions reached by random play (repeatable)."""
    rng = random.Random(seed)
    out = []
    while len(out) < count:
        s = GameState(3)
        for _ in range(rng.randint(min_plies, max_plies)):
            if s.is_terminal():
                break
            s = s.apply(rng.choice(s.legal_moves()))
        if not s.is_terminal():
            out.append(s)
    return out


class SearchTests(unittest.TestCase):
    def test_takes_immediate_win(self):
        s = play(GameState(3), [(0, 0), (1, 0), (0, 1), (1, 1)])      # X to move, (0,2) wins
        for agent in (MinimaxAgent(), AlphaBetaAgent(), AlphaBetaAgent(ordering=True)):
            self.assertEqual(agent.choose_move(s), (0, 2), agent.name)

    def test_blocks_immediate_loss(self):
        s = play(GameState(3), [(0, 0), (1, 1), (0, 1)])              # O to move, must block (0,2)
        for agent in (MinimaxAgent(), AlphaBetaAgent(), AlphaBetaAgent(ordering=True)):
            self.assertEqual(agent.choose_move(s), (0, 2), agent.name)

    def test_does_not_change_the_state(self):
        s = play(GameState(3), [(1, 1)])
        before = s.key()
        AlphaBetaAgent().choose_move(s)
        MinimaxAgent().choose_move(s)
        self.assertEqual(s.key(), before)

    def test_empty_3x3_is_a_draw_value(self):
        mm = MinimaxAgent()
        mm.choose_move(GameState(3))
        self.assertEqual(max(mm.move_values.values()), 0)

    def test_alphabeta_same_move_as_minimax_without_ordering(self):
        for s in random_positions(40):
            mm, ab = MinimaxAgent(), AlphaBetaAgent()
            self.assertEqual(mm.choose_move(s), ab.choose_move(s), s.board)

    def test_ordering_picks_an_equally_good_move(self):
        for s in random_positions(40, seed=2):
            mm = MinimaxAgent()
            mm.choose_move(s)
            best = max(mm.move_values.values())
            for agent in (AlphaBetaAgent(), AlphaBetaAgent(ordering=True)):
                move = agent.choose_move(s)
                self.assertEqual(mm.move_values[move], best, (agent.name, s.board))

    def test_alphabeta_visits_fewer_nodes(self):
        for s in random_positions(25, seed=3, max_plies=4):
            mm, ab, abo = MinimaxAgent(), AlphaBetaAgent(), AlphaBetaAgent(ordering=True)
            mm.choose_move(s); ab.choose_move(s); abo.choose_move(s)
            self.assertLessEqual(ab.nodes_evaluated, mm.nodes_evaluated)
        start = GameState(3)
        mm, ab, abo = MinimaxAgent(), AlphaBetaAgent(), AlphaBetaAgent(ordering=True)
        mm.choose_move(start); ab.choose_move(start); abo.choose_move(start)
        self.assertEqual(mm.nodes_evaluated, 549946)                  # known size of the full 3x3 tree
        self.assertLess(ab.nodes_evaluated, mm.nodes_evaluated / 10)
        self.assertLess(abo.nodes_evaluated, ab.nodes_evaluated)

    def test_never_loses_to_random_on_3x3(self):
        for cls in (MinimaxAgent, AlphaBetaAgent):
            for seed in range(3):
                rng = random.Random(seed)
                for ai_is_x in (True, False):
                    ai, rand = cls(), RandomAgent(seed=seed)
                    x, o = (ai, rand) if ai_is_x else (rand, ai)
                    winner = play_game(x, o, 3, rng=rng)["winner"]
                    self.assertNotEqual(winner, "O" if ai_is_x else "X", cls.__name__)

    def test_perfect_play_draws(self):
        for x, o in ((MinimaxAgent(), MinimaxAgent()), (AlphaBetaAgent(), AlphaBetaAgent(ordering=True)),
                     (MinimaxAgent(), AlphaBetaAgent())):
            self.assertIsNone(play_game(x, o, 3)["winner"])

    def test_node_counter_and_timer_are_filled_in(self):
        ab = AlphaBetaAgent()
        ab.timed_choose(GameState(3))
        self.assertGreater(ab.nodes_evaluated, 0)
        self.assertEqual(ab.total_nodes, ab.nodes_evaluated)
        self.assertGreater(ab.last_time, 0)

    def test_5x5_depth_limited_is_fast_legal_and_agrees(self):
        s = play(GameState(5), [(2, 2), (1, 1), (2, 1)])
        mm, ab = MinimaxAgent(), AlphaBetaAgent()
        m1, m2 = mm.choose_move(s), ab.choose_move(s)
        self.assertEqual(m1, m2)
        self.assertIn(m1, s.legal_moves())
        self.assertLess(ab.nodes_evaluated, mm.nodes_evaluated)

    def test_5x5_wins_and_blocks_with_depth_limit(self):
        s = play(GameState(5), [(0, 0), (4, 4), (0, 1), (4, 3), (0, 2), (3, 0)])   # X wins at (0,3)
        self.assertEqual(AlphaBetaAgent().choose_move(s), (0, 3))
        # O has three in row 3 with (2,0) already blocked by X, so X must block (2,4)
        s = play(GameState(5), [(2, 0), (2, 2), (0, 0), (2, 1), (4, 0), (2, 3)])
        self.assertEqual(AlphaBetaAgent().choose_move(s), (2, 4))

    def test_max_depth_option(self):
        a = AlphaBetaAgent(max_depth=2)
        a.choose_move(GameState(3))
        self.assertLess(a.nodes_evaluated, 100)
        with self.assertRaises(ValueError):
            MinimaxAgent(max_depth=0)

    def test_finished_game_raises(self):
        s = play(GameState(3), [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)])
        with self.assertRaises(ValueError):
            AlphaBetaAgent().choose_move(s)

    def test_trace_shows_pruned_branches(self):
        s = play(GameState(3), [(1, 1)])
        ab = AlphaBetaAgent()
        ab.choose_move(s)
        self.assertIsNotNone(ab.trace)
        self.assertGreater(ab.trace.total_pruned(), 0)
        text = render_trace(ab.trace)
        self.assertIn("[PRUNED]", text)
        ab2 = AlphaBetaAgent(trace_depth=0)
        ab2.choose_move(s)
        self.assertIsNone(ab2.trace)
        self.assertEqual(ab2.nodes_evaluated, ab.nodes_evaluated)     # tracing does not change the search


if __name__ == "__main__":
    unittest.main()
