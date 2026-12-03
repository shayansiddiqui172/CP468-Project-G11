# JESH part context: Expectiminimax and experiments (Person C)

Reference for the team. **These are notes, not slide text.** The presentation rules give a
zero if AI tools are used to create the presentation, so write the slides in your own words,
by hand. These notes were drafted with an AI assistant.

## Status (December 3, 2026)

| Item | State |
| --- | --- |
| `agents/expectiminimax_agent.py` | Written and tested |
| `experiments.py` (test harness) | Written and tested; trial runs against the random agent only |
| Minimax, Alpha-Beta (Person B) | Not in the repo yet |
| Gemini agent (Person D) | Not in the repo yet |
| Final results, charts, report sections | Waiting for the agents above |

## What I need from you

- **Person B:** `MinimaxAgent` and `AlphaBetaAgent` must work with no constructor arguments.
  On 5x5 they need a depth limit (please call the argument `max_depth`); a full 5x5 search
  will not finish and would stall the harness. Please also tell me exactly what
  `nodes_evaluated` counts, so the comparison is fair.
- **Person D:** count random fallback moves in `self.fallbacks`; the harness records it.
- **Everyone:** confirm the rules the code uses now: 4 in a row on 5x5, 20% slip chance.

## How to run

    python -m unittest discover -s tests          # all tests
    pip install matplotlib                        # only needed for charts
    python experiments.py                         # all finished agents except Gemini
    python experiments.py --games 10 --out results/quick
    python experiments.py --agents gemini expectiminimax --games 10 --sizes 3 --out results/gemini
    python experiments.py --sizes 5 --option expectiminimax:max_depth=3 --out results/depth3

Give each run its own `--out` folder, or it overwrites earlier results.
`main.py` does not pass the slip value to agents, so there Expectiminimax assumes 20%.

## How Expectiminimax works

It is Minimax for a game where a move might not land where it was aimed.

| Node | Who decides | Value |
| --- | --- | --- |
| MAX | our turn | highest value among our moves |
| MIN | opponent's turn | lowest value among their moves |
| CHANCE | the slip | probability-weighted average |

Terminal values: +1 win, -1 loss, 0 draw, from the agent's side.

With slip chance 0.2 the mark lands on the chosen square 80% of the time; the other 20% is
spread evenly over all legal squares, including the chosen one. So at one board:

    value(move) = 0.2 * average(value of every landing square) + 0.8 * value(chosen square)

**Example.** X to move; rows and columns are numbered from 1.

         1  2  3
     1   X  X  .
     2   O  O  .
     3   .  .  .

| X lands on | Value after landing | Value of choosing it |
| --- | --- | --- |
| (1,3) | 1.000 | 0.745 |
| (2,3) | 0.024 | -0.036 |
| (3,1) | -0.775 | -0.675 |
| (3,2) | -0.817 | -0.709 |
| (3,3) | -0.817 | -0.709 |

The average landing value is -0.277. The agent picks (1,3). It is worth less than 1 because
the winning move can still slip.

**Speed-ups**
- All moves from one board share the same landing squares, so each child is valued once.
- A cache (transposition table) searches each board once; it is cleared before every move.
- On 5x5 the search stops after 2 moves (ours and the reply) and uses a heuristic.

**Heuristic.** If the side to move needs one more mark, the position scores strongly for that
side. Otherwise it counts lines only one player has marks in, each extra mark worth 10 times
more. The result stays below a real win or loss. The weights were chosen by hand, not tuned.

**Checks.** `tests/test_expectiminimax.py` compares the agent with a slower, direct version
built on `GameState.chance_outcomes`, including slip 0, where it is ordinary Minimax.

## How the test harness works

1. **Matches:** for each board size, slip value and pair of agents it plays 100 games. Each
   agent moves first in half. Every game gets fresh agents and seeds derived from `--seed` (468).
2. **Benchmark:** each search agent chooses one move from the same positions. Nodes and the
   median time of three runs are recorded. Use this, not match averages, to compare speed.

Outputs in `--out`: `games.csv` (every game), `summary.csv` (wins, losses, draws),
`benchmark.csv` (nodes and time), `summary.md` (both tables), `run_info.json`, and charts.

## Trial numbers (not final)

First move on an empty board, one machine (a Mac). Times will differ elsewhere.

| Setting | Nodes | Time |
| --- | --- | --- |
| 3x3, no slip, cache off | 549,946 | 1.4 s |
| 3x3, no slip | 5,478 | 0.04 s |
| 3x3, slip 0.2 | 21,645 | 0.04 s |
| 5x5, slip 0.2, depth 2 (default) | 1,251 | 0.007 s |
| 5x5, slip 0.2, depth 3 | 21,951 | 0.1 s |
| 5x5, slip 0.2, depth 4 | 249,651 | 1.2 s |

Expectiminimax against the random agent, 100 games per row, seed 468:

| Board | Slip | Wins | Draws | Losses |
| --- | --- | --- | --- | --- |
| 3x3 | 0 | 91 | 9 | 0 |
| 3x3 | 0.2 | 91 | 7 | 2 |
| 5x5 | 0 | 100 | 0 | 0 |
| 5x5 | 0.2 | 98 | 1 | 1 |

## Cautions for the final results

- Nodes here = boards actually searched (cached ones are not counted) plus chance nodes.
- Compare agents on 5x5 at the same depth.
- With no slip, two non-random agents replay the same games; check `different_games` before
  quoting a win rate.
- Take all timings on the same computer, and every number in the report from a saved run.

## Presentation: what our part has to answer

Answer each in your own words, using the sections above.

- Why does a game with chance need something other than Minimax?
- What do MAX, MIN and CHANCE nodes each compute? (Show a small tree.)
- How was it made fast enough for 3x3 and 5x5?
- How were the experiments run so that others can repeat them?
- What did the results show, and how did cost grow from 3x3 to 5x5? (Needs final runs.)
- What are the limits? (Depth limit, hand-picked heuristic weights, no pruning of chance nodes.)

The rubric also asks for each member's part to be labelled, and the talk must fit 10 minutes.
