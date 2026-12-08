# CP468 Project 1: Multi-Agent Decision Making in Games (Group 11)

Tic-tac-toe on a 3x3 and a 5x5 board, played by Minimax, Alpha-Beta pruning, Expectiminimax
(for a version of the game with chance) and a Gemini LLM agent. Human vs AI and AI vs AI.

Setup and run instructions are in [README.txt](README.txt), the file that goes in the code zip.

    python main.py --mode human-vs-ai --ai alphabeta
    python main.py --mode ai-vs-ai --x expectiminimax --o minimax --slip 0.2
    python -m unittest discover -s tests
    python experiments.py --games 20
    python game_trees.py

## Who wrote what

| Person | Part | Files |
| --- | --- | --- |
| Shayan Siddiqui | Game, both modes, display, pruned-branch view | `game.py`, `play.py`, `main.py`, `prune_trace.py`, `agents/base.py`, `agents/human_agent.py`, `agents/random_agent.py` |
| Pranavan Sivasithamparam | Minimax, Alpha-Beta, zip builder | `agents/minimax_agent.py`, `agents/alphabeta_agent.py`, `agents/search_common.py`, `build_zip.py`, `README.txt` |
| Jeshuran Wijayakumar | Expectiminimax, experiments, game trees | `agents/expectiminimax_agent.py`, `experiments.py`, `game_trees.py` |
| Ali Kiyani | Gemini agent | `agents/gemini_agent.py`, `gemini_config.json` |

## Where each deliverable gets its material

| Deliverable | In this repo |
| --- | --- |
| Code zip | `python build_zip.py` builds it and refuses if it finds an API key |
| Report: pseudocode | The comment at the top of each file in `agents/` |
| Report: Gemini setup | `gemini_config.json`, `agents/gemini_agent.py`, `README.txt` section 1 |
| Report: tables and charts | `results/final/` (`summary.md` and the `.png` charts) |
| Poster: game trees | `results/trees/` |
| Poster: scalability | `results/depth/depth_comparison.csv` |

[results/README.txt](results/README.txt) lists the command behind every results folder.

The report PDF, poster and slides are not in this repo. `README_TEAM.md` and
`JESH_PART_CONTEXT.md` are team notes and are left out of the zip.

## Not done yet

Gemini has only been run against the random agent (4 games, `results/gemini_test/`). The
assignment asks for win rates against Gemini, so someone with an API key still has to run:

    python experiments.py --agents gemini random minimax alphabeta expectiminimax --games 10 --sizes 3 --out results/gemini
