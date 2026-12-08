"""Command-line entry point.

Examples:
  python main.py --mode human-vs-ai --ai random
  python main.py --mode ai-vs-ai --x random --o random --size 5
  python main.py --mode human-vs-ai --ai alphabeta --show-trace
  python main.py --list-agents
"""
import argparse
import random

from agents import available_agents, make_agent
from play import play_game


def build_parser():
    p = argparse.ArgumentParser(description="CP468 Project 1: multi-agent games")
    p.add_argument("--mode", choices=["human-vs-ai", "ai-vs-ai"], default="human-vs-ai")
    p.add_argument("--ai", default="random", help="the AI opponent in human-vs-ai mode")
    p.add_argument("--human-plays", choices=["X", "O"], default="X", help="X moves first")
    p.add_argument("--x", default="random", help="agent for X in ai-vs-ai mode")
    p.add_argument("--o", default="random", help="agent for O in ai-vs-ai mode")
    p.add_argument("--size", type=int, default=3, help="board size n (n x n)")
    p.add_argument("--win", type=int, default=None, help="marks in a row to win (default 3 on 3x3, 4 on bigger)")
    p.add_argument("--slip", type=float, default=0.0, help="chance-variant slip probability, e.g. 0.2")
    p.add_argument("--games", type=int, default=1, help="number of games (ai-vs-ai only)")
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--show-trace", action="store_true", help="show pruned branches after each Alpha-Beta move")
    p.add_argument("--list-agents", action="store_true")
    return p


def build_agent(name, slip):
    """Expectiminimax has to be told the slip chance of the game being played."""
    return make_agent(name, slip=slip) if name == "expectiminimax" else make_agent(name)


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.list_agents:
        print("Agents ready to use:", ", ".join(available_agents()))
        return
    rng = random.Random(args.seed)
    if args.mode == "human-vs-ai":
        human, ai = make_agent("human"), build_agent(args.ai, args.slip)
        x, o = (human, ai) if args.human_plays == "X" else (ai, human)
        play_game(x, o, args.size, args.win, args.slip, rng, verbose=True, show_trace=args.show_trace)
        return

    tally = {"X": 0, "O": 0, None: 0}
    for g in range(args.games):
        x, o = build_agent(args.x, args.slip), build_agent(args.o, args.slip)
        result = play_game(x, o, args.size, args.win, args.slip, rng,
                           verbose=(args.games == 1), show_trace=args.show_trace)
        tally[result["winner"]] += 1
    if args.games > 1:
        print(f"{args.games} games, {args.x} (X) vs {args.o} (O): "
              f"X wins {tally['X']}, O wins {tally['O']}, draws {tally[None]}")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as problem:      # e.g. the Gemini agent without an API key
        raise SystemExit(f"Cannot continue: {problem}")
