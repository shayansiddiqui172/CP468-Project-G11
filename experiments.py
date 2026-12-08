"""Experiment harness (Person C): many games per matchup plus a search benchmark.

Examples:
  python experiments.py                              # every finished agent except Gemini
  python experiments.py --games 20 --agents expectiminimax random
  python experiments.py --agents gemini alphabeta --games 10 --sizes 3
  python experiments.py --option expectiminimax:max_depth=3 --sizes 5 --out results/depth3

Written to --out (default: results/):
  games.csv       one row per game
  summary.csv     wins, losses, draws, nodes and time for each agent against each opponent
  benchmark.csv   nodes and time to choose one move from fixed positions
  summary.md      the two tables, ready to copy into the report
  run_info.json   the settings used, so a run can be repeated
  memory.csv      peak memory for one move from the same positions (only with --memory)
  *.png           charts (only if matplotlib is installed)

Fairness and repeatability:
  * in each matchup the two agents take turns playing X (who moves first)
  * each game's random numbers (slips and the random agent) come from --seed,
    so the same command gives the same games again. Times vary between computers,
    and Gemini replies are not repeatable.
"""
import argparse
import csv
import gc
import itertools
import json
import platform
import random
import statistics
import sys
import time
import tracemalloc
from datetime import datetime
from pathlib import Path

from agents import REGISTRY, available_agents, make_agent
from game import GameState
from play import play_game

# Positions for the search benchmark: moves already played, X first. 0-indexed.
POSITIONS = {
    3: {"empty": [], "after 2 moves": [(1, 1), (0, 0)]},
    5: {"empty": [], "after 6 moves": [(2, 2), (1, 1), (2, 1), (2, 3), (1, 2), (3, 2)]},
}

GAME_FIELDS = ["board", "win_length", "slip", "game", "seed", "x", "o", "winner", "moves", "slipped",
               "x_moves", "x_nodes", "x_time_s", "x_fallbacks",
               "o_moves", "o_nodes", "o_time_s", "o_fallbacks"]
SUMMARY_FIELDS = ["board", "slip", "agent", "opponent", "games", "wins", "losses", "draws",
                  "win_rate", "not_lose_rate", "nodes_per_move", "ms_per_move",
                  "fallbacks", "different_games"]
BENCH_FIELDS = ["board", "slip", "position", "agent", "nodes", "median_ms", "move"]
MEMORY_FIELDS = ["board", "slip", "position", "agent", "peak_kib", "table_entries"]


def parse_options(items):
    """['expectiminimax:max_depth=3'] -> {'expectiminimax': {'max_depth': 3}}"""
    options = {}
    for item in items:
        try:
            agent, pair = item.split(":", 1)
            key, text = pair.split("=", 1)
        except ValueError:
            raise SystemExit(f"--option must look like agent:name=value, got '{item}'")
        words = {"none": None, "true": True, "false": False}
        value = words.get(text.lower(), text)
        if value is text:
            for cast in (int, float):
                try:
                    value = cast(text)
                    break
                except ValueError:
                    pass
        options.setdefault(agent, {})[key] = value
    return options


def build_agent(name, slip, seed, options):
    """A fresh agent, told the slip chance or given a seed where it takes one."""
    kwargs = {}
    if name == "random":
        kwargs["seed"] = seed
    if name == "expectiminimax":
        kwargs["slip"] = slip
    kwargs.update(options.get(name, {}))
    return make_agent(name, **kwargs)


def run_game(n, k, slip, index, x_name, o_name, base_seed, options):
    # Each game's seeds depend only on its own settings, so rerunning one matchup
    # on its own gives the same games as running everything.
    label = f"{base_seed}|{n}|{k}|{slip}|{x_name}|{o_name}|{index}"
    seeder = random.Random(label)
    slip_seed, x_seed, o_seed = (seeder.randrange(2 ** 32) for _ in range(3))
    x = build_agent(x_name, slip, x_seed, options)
    o = build_agent(o_name, slip, o_seed, options)
    result = play_game(x, o, n, k, slip, random.Random(slip_seed))
    row = {
        "board": n, "win_length": result["final_state"].k, "slip": slip, "game": index,
        "seed": slip_seed, "x": x_name, "o": o_name, "winner": result["winner"] or "draw",
        "moves": len(result["moves"]),
        "slipped": sum(chosen != landed for _, chosen, landed in result["moves"]),
    }
    for side, agent in (("x", x), ("o", o)):
        row[f"{side}_moves"] = agent.moves_made
        row[f"{side}_nodes"] = agent.total_nodes
        row[f"{side}_time_s"] = round(agent.total_time, 6)
        # Gemini: number of random fallback moves, if the agent counts them
        row[f"{side}_fallbacks"] = getattr(agent, "fallbacks", "")
    record = tuple((chosen, landed) for _, chosen, landed in result["moves"])
    return row, record


def summarise(games):
    """games: list of (row, record). One line per (board, slip, agent, opponent)."""
    groups = {}
    for row, record in games:
        for side, other in (("x", "o"), ("o", "x")):
            key = (row["board"], row["slip"], row[side], row[other])
            g = groups.setdefault(key, {"games": 0, "wins": 0, "losses": 0, "draws": 0, "moves": 0,
                                        "nodes": 0, "time": 0.0, "fallbacks": None, "records": set()})
            g["games"] += 1
            if row["winner"] == "draw":
                g["draws"] += 1
            elif row["winner"] == side.upper():
                g["wins"] += 1
            else:
                g["losses"] += 1
            g["moves"] += row[f"{side}_moves"]
            g["nodes"] += row[f"{side}_nodes"]
            g["time"] += row[f"{side}_time_s"]
            if row[f"{side}_fallbacks"] != "":
                g["fallbacks"] = (g["fallbacks"] or 0) + row[f"{side}_fallbacks"]
            g["records"].add((side, record))

    summary = []
    for (board, slip, agent, opponent), g in sorted(groups.items()):
        moves = max(g["moves"], 1)
        summary.append({
            "board": board, "slip": slip, "agent": agent, "opponent": opponent,
            "games": g["games"], "wins": g["wins"], "losses": g["losses"], "draws": g["draws"],
            "win_rate": round(g["wins"] / g["games"], 3),
            "not_lose_rate": round((g["wins"] + g["draws"]) / g["games"], 3),
            "nodes_per_move": round(g["nodes"] / moves, 1),
            "ms_per_move": round(1000 * g["time"] / moves, 3),
            "fallbacks": "" if g["fallbacks"] is None else g["fallbacks"],
            # two non-random agents with slip 0 replay one game: not independent trials
            "different_games": len(g["records"]),
        })
    return summary


def benchmark(sizes, slips, agents, options, repeats, k):
    """Nodes and time for ONE move from the same positions: the fair speed comparison."""
    rows = []
    for n, slip, name in itertools.product(sizes, slips, agents):
        if name in ("random", "gemini"):
            continue                      # no game tree to measure
        for label, moves in POSITIONS.get(n, {"empty": []}).items():
            state = GameState(n, k)
            for move in moves:
                state = state.apply(move)
            print(f"  benchmark {n}x{n} slip={slip:g} {name}, {label}", flush=True)
            times = []
            for _ in range(repeats):
                agent = build_agent(name, slip, 0, options)
                move = agent.timed_choose(state)
                times.append(agent.last_time)
            rows.append({"board": n, "slip": slip, "position": label, "agent": name,
                         "nodes": agent.nodes_evaluated,
                         "median_ms": round(1000 * statistics.median(times), 3),
                         "move": f"({move[0] + 1},{move[1] + 1})"})
    return rows


def memory_use(sizes, slips, agents, options, k):
    """Peak memory allocated while choosing ONE move from the benchmark positions.

    Measured in a separate pass because tracing every allocation slows the search,
    so these moves are never the ones that are timed."""
    rows = []
    for n, slip, name in itertools.product(sizes, slips, agents):
        if name in ("random", "gemini"):
            continue
        for label, moves in POSITIONS.get(n, {"empty": []}).items():
            state = GameState(n, k)
            for move in moves:
                state = state.apply(move)
            print(f"  memory {n}x{n} slip={slip:g} {name}, {label}", flush=True)
            agent = build_agent(name, slip, 0, options)
            gc.collect()                  # so leftovers of the previous search are not counted
            tracemalloc.start()
            agent.choose_move(state)
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            rows.append({"board": n, "slip": slip, "position": label, "agent": name,
                         "peak_kib": round(peak / 1024, 1),
                         # boards kept in the transposition table, for agents that have one
                         "table_entries": getattr(agent, "table_size", "")})
    return rows


def write_csv(path, fields, rows):
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def markdown_table(fields, rows):
    lines = ["| " + " | ".join(fields) + " |", "|" + "---|" * len(fields)]
    lines += ["| " + " | ".join(str(row[f]) for f in fields) + " |" for row in rows]
    return "\n".join(lines)


def make_charts(out, summary, bench):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib is not installed, so no charts were made (pip install matplotlib).")
        return

    # Benchmark: nodes and time by board size, one bar per agent (log scale)
    for field, label, filename in (("nodes", "nodes evaluated", "nodes.png"),
                                   ("median_ms", "time per move (ms)", "time.png")):
        empty = [r for r in bench if r["position"] == "empty"]
        if not empty:
            continue
        boards = sorted({(r["board"], r["slip"]) for r in empty})
        names = sorted({r["agent"] for r in empty})
        fig, ax = plt.subplots(figsize=(8, 4.5))
        width = 0.8 / len(names)
        for i, name in enumerate(names):
            found = {(r["board"], r["slip"]): r[field] for r in empty if r["agent"] == name}
            ax.bar([j + i * width for j in range(len(boards))],
                   [found.get(b, 0) for b in boards], width, label=name)
        ax.set_xticks([j + width * (len(names) - 1) / 2 for j in range(len(boards))])
        ax.set_xticklabels([f"{n}x{n}, slip {s:g}" for n, s in boards])
        ax.set_yscale("log")
        ax.set_ylabel(label)
        ax.set_title(f"First move on an empty board: {label}")
        ax.legend()
        fig.tight_layout()
        fig.savefig(out / filename, dpi=150)
        plt.close(fig)

    # Game results: stacked win / draw / loss bar for each matchup
    for board, slip in sorted({(r["board"], r["slip"]) for r in summary}):
        # each pairing once (the reverse row is its mirror image), random always second
        rows = [r for r in summary
                if r["board"] == board and r["slip"] == slip and r["agent"] != "random"
                and (r["opponent"] == "random" or r["agent"] < r["opponent"])]
        if not rows:
            continue
        labels = [f"{r['agent']} vs {r['opponent']}" for r in rows]
        left = [0] * len(rows)
        fig, ax = plt.subplots(figsize=(9, 1.5 + 0.45 * len(rows)))
        for field, colour in (("wins", "#2b6cb0"), ("draws", "#a0aec0"), ("losses", "#dd6b20")):
            share = [100 * r[field] / r["games"] for r in rows]
            ax.barh(labels, share, left=left, label=field, color=colour)
            left = [a + b for a, b in zip(left, share)]
        ax.invert_yaxis()
        ax.set_xlabel("% of games (for the first agent named)")
        ax.set_title(f"Results on {board}x{board}, slip {slip:g}")
        ax.legend(loc="center left", bbox_to_anchor=(1.02, 0.5))   # clear of the bars
        fig.tight_layout()
        fig.savefig(out / f"results_{board}x{board}_slip{slip:g}.png", dpi=150, bbox_inches="tight")
        plt.close(fig)


def build_parser():
    p = argparse.ArgumentParser(description="CP468 Project 1: experiments")
    p.add_argument("--agents", nargs="+", help="default: every finished agent except human and gemini")
    p.add_argument("--sizes", nargs="+", type=int, default=[3, 5])
    p.add_argument("--slips", nargs="+", type=float, default=[0.0, 0.2])
    p.add_argument("--games", type=int, default=100, help="games per matchup (use an even number)")
    p.add_argument("--win", type=int, default=None, help="marks in a row (default: the game's rule)")
    p.add_argument("--seed", type=int, default=468)
    p.add_argument("--repeats", type=int, default=3, help="timing repeats in the benchmark")
    p.add_argument("--option", action="append", default=[], help="agent setting, e.g. expectiminimax:max_depth=3")
    p.add_argument("--memory", action="store_true", help="also record peak memory for one move (memory.csv)")
    p.add_argument("--out", default="results")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    ready = available_agents()
    agents = args.agents or [a for a in ready if a not in ("human", "gemini")]
    missing = [a for a in agents if a not in ready]
    if missing or "human" in agents:
        raise SystemExit(f"Cannot run {missing or ['human']}. Finished agents: {', '.join(ready)}")
    # a fixed order, so the seeds do not depend on the order typed after --agents
    agents = sorted(set(agents), key=list(REGISTRY).index)
    if len(agents) < 2:
        raise SystemExit("Need at least two different agents to play games.")
    if args.games % 2:
        print("Warning: with an odd number of games one agent moves first once more than the other.")
    options = parse_options(args.option)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    print("Agents:", ", ".join(agents))

    started = time.time()
    (out / "run_info.json").write_text(json.dumps({
        "command": sys.argv[1:] if argv is None else argv, "settings": vars(args), "agents": agents,
        "date": datetime.now().isoformat(timespec="seconds"),
        "python": platform.python_version(), "machine": platform.platform(),
    }, indent=2))

    games = []
    # Rows are written as games finish, so an interrupted run keeps what it has.
    with open(out / "games.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=GAME_FIELDS)
        writer.writeheader()
        for n, slip, (first, second) in itertools.product(
                args.sizes, args.slips, itertools.combinations(agents, 2)):
            print(f"  {args.games} games {n}x{n} slip={slip:g}: {first} vs {second}", flush=True)
            for i in range(args.games):
                x, o = (first, second) if i % 2 == 0 else (second, first)
                row, record = run_game(n, args.win, slip, i, x, o, args.seed, options)
                writer.writerow(row)
                f.flush()
                games.append((row, record))

    summary = summarise(games)
    write_csv(out / "summary.csv", SUMMARY_FIELDS, summary)
    bench = benchmark(args.sizes, args.slips, agents, options, args.repeats, args.win)
    write_csv(out / "benchmark.csv", BENCH_FIELDS, bench)
    tables = ("## Game results\n\n" + markdown_table(SUMMARY_FIELDS, summary)
              + "\n\n## Search benchmark (one move)\n\n" + markdown_table(BENCH_FIELDS, bench) + "\n")
    if args.memory:
        memory = memory_use(args.sizes, args.slips, agents, options, args.win)
        write_csv(out / "memory.csv", MEMORY_FIELDS, memory)
        tables += "\n## Peak memory (one move)\n\n" + markdown_table(MEMORY_FIELDS, memory) + "\n"
    (out / "summary.md").write_text(tables)
    make_charts(out, summary, bench)
    print(f"Done in {time.time() - started:.1f}s. Results are in {out}/")


if __name__ == "__main__":
    main()
