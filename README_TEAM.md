# CP468 Project 1 - shared game environment (Person A)

Run everything from this folder with Python 3 (no packages needed).

    python main.py --mode human-vs-ai --ai random          # you play X
    python main.py --mode ai-vs-ai --x random --o random --size 5
    python main.py --mode ai-vs-ai --games 200 --size 3     # win counts
    python main.py --list-agents
    python -m unittest discover -s tests                    # 19 tests for the game

## Rules (agree as a team)
Two players, X moves first, n x n board, k in a row wins. Default k = 3 on 3x3, 4 on 5x5
(`--win` overrides). Moves are (row, col), 0-indexed in code; the screen and the human prompt use 1-indexed.

## What every agent needs
Create ONE file and ONE class, with exactly these names, constructor with no required arguments:

| Owner | File | Class |
| --- | --- | --- |
| B | agents/minimax_agent.py | MinimaxAgent |
| B | agents/alphabeta_agent.py | AlphaBetaAgent |
| C | agents/expectiminimax_agent.py | ExpectiminimaxAgent |
| D | agents/gemini_agent.py | GeminiAgent |

    from agents.base import Agent

    class MinimaxAgent(Agent):
        name = "minimax"
        def choose_move(self, state):
            self.begin_move()                 # resets nodes_evaluated
            ...                               # self.nodes_evaluated += 1 per node you evaluate
            return (row, col)                 # must be a legal move

Time is measured for you (`timed_choose`). Per-game totals are in `agent.total_nodes` and `agent.total_time`.

## GameState methods (game.py)
- `state.legal_moves()` list of (row, col); empty when the game is over
- `state.apply(move)` returns a NEW state (never changes the old one)
- `state.is_terminal()`, `state.winner()` ('X', 'O' or None), `state.is_draw()`
- `state.utility(player)` +1 win, -1 loss, 0 draw (0 if not finished: use your own heuristic if you cut off early)
- `state.to_move` 'X' or 'O', `state.other()` the opponent
- `state.key()` hashable (board, player to move) for caching
- `state.chance_outcomes(move, slip=0.2)` list of (probability, next_state) for Expectiminimax

## Chance rule (for Person C)
With probability `slip` the mark lands on a uniformly random legal square instead of the one chosen
(it can still be the chosen one); otherwise it lands where chosen. `--slip 0.2` plays this variant in
the game loop, and `chance_outcomes` gives the exact probabilities for the chance nodes. Change `slip`
in one place if we pick a different number.

## Showing pruned branches (for Person B)
Alpha-Beta fills a `PruneTrace` (prune_trace.py), sets `self.trace = trace` before returning, and the UI
prints it with `--show-trace`. Pruned moves print as `[PRUNED]`.

    trace = PruneTrace(max_depth=2)
    child = trace.open(parent, move, alpha, beta)   # parent starts as trace.root; returns None when too deep
    trace.close(child, value)
    trace.cut(node, skipped_moves, alpha, beta)     # when you break out of the loop
    self.trace = trace

All trace calls accept None, so deeper recursion levels need no extra code.

## For Person C's test harness
`play.play_game(x_agent, o_agent, n=3, k=None, slip=0.0, rng=random.Random(seed))` plays one game and
returns winner, moves, and nodes and time for each side. Make a fresh agent per game.
