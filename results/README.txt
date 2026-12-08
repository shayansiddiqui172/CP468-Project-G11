Saved results (Group 11)
========================

Every folder was written by the code in this zip. run_info.json in each folder records the exact
settings, the date, the Python version and the computer. Node counts, moves and game results
repeat exactly with the same command; times depend on the computer. Run from the folder that
contains main.py.

final/            The main run: random, Minimax, Alpha-Beta and Expectiminimax, every pair,
                  3x3 and 5x5, slip 0 and 0.2, 100 games per pair, seed 468.
                      python experiments.py --out results/final
                  summary.md      both tables (game results, one-move benchmark)
                  summary.csv     wins, losses, draws, nodes and time per move
                  benchmark.csv   nodes and time to choose one move from fixed positions
                  games.csv       one row per game
                  nodes.png, time.png            first move on an empty board
                  results_NxN_slipS.png          win / draw / loss for each pair

depth/            Scalability on 5x5: the same benchmark at search depth 1 to 4 (no games).
                  d1 to d4 hold one run each; depth_comparison.csv joins their benchmark.csv
                  files with a depth column. For depth N:
                      python experiments.py --agents minimax alphabeta expectiminimax --sizes 5 --games 0
                          --option minimax:max_depth=N --option alphabeta:max_depth=N
                          --option expectiminimax:max_depth=N --out results/depth/dN

ordering/         Alpha-Beta with move ordering (centre squares first), benchmark only.
                      python experiments.py --agents alphabeta random --games 0
                          --option alphabeta:ordering=true --out results/ordering

ordering_depth4/  The same on 5x5 at depth 4.
                      python experiments.py --agents alphabeta random --games 0 --sizes 5
                          --option alphabeta:ordering=true --option alphabeta:max_depth=4
                          --out results/ordering_depth4

no_cache/         Expectiminimax with its table of searched boards turned off, benchmark only.
                      python experiments.py --agents expectiminimax random --games 0
                          --option expectiminimax:use_cache=false --out results/no_cache

memory/           Peak memory while choosing one move (memory.csv), measured with Python's
                  tracemalloc. table_entries is the number of boards Expectiminimax stored.
                      python experiments.py --games 0 --memory --out results/memory

memory_no_cache/  The same for Expectiminimax with its table turned off.
                      python experiments.py --agents expectiminimax random --games 0 --memory
                          --option expectiminimax:use_cache=false --out results/memory_no_cache

memory_no_trace/  The same for Alpha-Beta without the record it keeps for --show-trace.
                      python experiments.py --agents alphabeta random --games 0 --memory
                          --option alphabeta:trace_depth=0 --out results/memory_no_trace

memory_depth4/    The same on 5x5 at depth 4.
                      python experiments.py --agents minimax alphabeta expectiminimax --sizes 5
                          --games 0 --memory --option minimax:max_depth=4
                          --option alphabeta:max_depth=4 --option expectiminimax:max_depth=4
                          --out results/memory_depth4

trees/            Game trees for Minimax, Alpha-Beta and Expectiminimax from one position.
                      python game_trees.py

gemini_test/      Gemini against the random agent, 3x3, no slip, 4 games. Needs an API key,
                  and Gemini replies do not repeat exactly.
                      python experiments.py --agents gemini random --games 4 --sizes 3 --slips 0
                          --out results/gemini_test

Reading the numbers
-------------------
* Compare speed with benchmark.csv (one move from the same position), not with the per-move
  averages in summary.csv, which depend on how long each game lasted.
* Minimax and Alpha-Beta count every board the search visits. Expectiminimax counts each board
  once per move and adds its chance nodes, so its low 3x3 count comes from its table, not from
  pruning. no_cache/ shows it without the table.
* With slip 0, two agents that never choose at random replay the same games. The
  different_games column in summary.csv says how many different games a row rests on.
* On 5x5 all three search 3 moves ahead by default, but Expectiminimax's score for an unfinished
  board also checks for an immediate win, so the 5x5 results are not a test of chance nodes alone.
* Minimax and Alpha-Beta choose the same moves, so a gap between them with slip on is luck.
