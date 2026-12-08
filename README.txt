CP468 Project 1 - Multi-Agent Game Playing (Group 11)
=====================================================

Two-player tic-tac-toe on a 3x3 and a 5x5 board, played by AI agents:
Minimax, Alpha-Beta pruning, Expectiminimax (chance version of the game), and a Gemini LLM agent.
Works in Human vs AI and AI vs AI modes. We compare run time, nodes evaluated and win rate.

1. SETUP
--------
* Python 3.9 or newer (developed on 3.12). No packages are needed to play or run the agents.
* Optional, only for the charts made by experiments.py and game_trees.py:   pip install matplotlib
* Optional, only for the Gemini agent: put your own key in an environment variable. The key is
  NOT included in this zip and must never be written into a file.
      Linux / macOS:        export GEMINI_API_KEY="your-key"
      Windows PowerShell:   $env:GEMINI_API_KEY="your-key"
  Without a key the Gemini agent cannot be used; every other agent works without internet.
  The other Gemini settings are in gemini_config.json: model, endpoint, timeout, temperature,
  reply format, and the name of the environment variable that holds the key.

Run every command below from the folder that contains main.py.

2. RULES
--------
* X moves first. A move is a square on an n x n board.
* 3x3 board: 3 in a row wins. 5x5 board: 4 in a row wins (change with --win).
* Chance variant (--slip 0.2): with probability 0.2 the mark lands on a random legal square
  instead of the chosen one. Expectiminimax is built for this; Minimax/Alpha-Beta assume no chance.
* On the screen and in the human prompt, rows and columns are numbered from 1.

3. PLAY
-------
  python main.py --mode human-vs-ai --ai alphabeta               # you are X, Alpha-Beta is O
  python main.py --mode human-vs-ai --ai minimax --human-plays O  # you move second
  python main.py --mode human-vs-ai --ai alphabeta --size 5
  python main.py --mode human-vs-ai --ai expectiminimax --slip 0.2
  python main.py --mode ai-vs-ai --x alphabeta --o random         # one game, shown move by move
  python main.py --mode ai-vs-ai --x minimax --o alphabeta --games 20 --seed 1
  python main.py --list-agents                                    # agents available

Agent names: random, minimax, alphabeta, expectiminimax, gemini, human.
After each AI move the screen shows the nodes evaluated and the time taken.

Show the branches Alpha-Beta pruned (they are marked [PRUNED]):
  python main.py --mode ai-vs-ai --x alphabeta --o random --show-trace

4. EXPERIMENTS (results tables and charts)
------------------------------------------
  python experiments.py --games 20 --agents minimax alphabeta expectiminimax random
  python experiments.py --agents alphabeta --sizes 5 --option alphabeta:max_depth=5 --out results/depth5
Writes games.csv, summary.csv, benchmark.csv, summary.md (and .png charts if matplotlib is installed)
into --out (default results/). The same --seed gives the same games again; timings differ per computer.
Gemini replies cannot be repeated exactly, and Gemini needs the API key from step 1.

Peak memory for one move (written to memory.csv; --games 0 skips the games):
  python experiments.py --games 0 --memory --out results/memory

Game trees for Minimax, Alpha-Beta and Expectiminimax, drawn from one small position:
  python game_trees.py                                            # writes results/trees/*.png

The results we report are saved in results/ (see results/README.txt for the command behind each folder).

5. TESTS
--------
  python -m unittest discover -s tests
(52 tests. Takes up to a minute: the Minimax tests search the whole 3x3 tree.)

6. AGENT OPTIONS
----------------
Minimax and Alpha-Beta:
  max_depth    plies to look ahead. None = to the end of the game. Default "auto" = to the end on
               3x3, 3 plies on bigger boards (a full 5x5 search would never finish), with a heuristic
               score at the cut-off.
  ordering     (Alpha-Beta only) True = try squares nearest the centre first. Default False.
  trace_depth  (Alpha-Beta only) levels recorded for --show-trace. Default 2.
Expectiminimax:
  max_depth    as above.
  slip         the slip chance the agent plans for. main.py and experiments.py set it to the
               game's --slip value.
  use_cache    False turns off the table of boards already searched. Default True.
Pass them in experiments.py like:   --option alphabeta:ordering=True   --option minimax:max_depth=2

7. WHAT NODES EVALUATED MEANS
-----------------------------
Every state the search visits counts as one node (the root, max nodes, min nodes, finished games and
states where the depth limit stops the search). States skipped by pruning are not counted.
Expectiminimax counts each board once per move (a board found in its table is not counted again)
and adds one node for every chance node.
Time is measured with time.perf_counter() around choose_move().

8. FILES
--------
  main.py                    command-line entry point (both modes)
  game.py                    GameState: board, turn, legal moves, apply move, winner, chance outcomes
  play.py                    game loop shared by the UI, tests and experiments
  prune_trace.py             records and prints the pruned Alpha-Beta branches
  experiments.py             test harness: many games per matchup, tables, charts
  game_trees.py              draws the three game trees
  gemini_config.json         Gemini API settings (no key)
  results/                   saved results, charts and game trees
  build_zip.py               builds this zip and checks that no API key is inside
  agents/                    base.py (shared interface), minimax_agent.py, alphabeta_agent.py,
                             search_common.py (shared heuristic/depth/ordering), expectiminimax_agent.py,
                             gemini_agent.py, random_agent.py, human_agent.py
  tests/                     unit tests
