"""Game loop shared by the command line, the tests and Person C's harness."""
import random

from game import GameState
from prune_trace import render_trace


def play_game(x_agent, o_agent, n=3, k=None, slip=0.0, rng=None, verbose=False, show_trace=False, say=print):
    """Play one full game. Returns a dict with the result and the stats of both agents.

    slip > 0 plays the chance variant: a chosen move lands on a random legal square
    with probability `slip` (the same rule as GameState.chance_outcomes)."""
    rng = rng or random.Random()
    agents = {"X": x_agent, "O": o_agent}
    for a in agents.values():
        a.reset_game_stats()
    state = GameState(n, k)
    moves = []
    if verbose:
        say(f"\n{n}x{n} board, {state.k} in a row wins. X = {x_agent.name}, O = {o_agent.name}"
            + (f", slip chance = {slip:g}" if slip else ""))
        say(state)

    while not state.is_terminal():
        player = state.to_move
        agent = agents[player]
        move = agent.timed_choose(state)
        if move not in state.legal_moves():
            raise ValueError(f"{agent.name} chose an illegal move {move}")
        landed = move
        if slip and rng.random() < slip:
            landed = rng.choice(state.legal_moves())
        state = state.apply(landed)
        moves.append((player, move, landed))
        if verbose:
            say(f"\n{player} ({agent.name}) chose ({move[0] + 1},{move[1] + 1})"
                f" in {agent.last_time:.4f}s, {agent.nodes_evaluated} nodes")
            if landed != move:
                say(f"  The move slipped! The mark landed on ({landed[0] + 1},{landed[1] + 1}) instead.")
            if show_trace and getattr(agent, "trace", None) is not None:
                say(render_trace(agent.trace, who=f"for {player} "))
            say(state)

    winner = state.winner()
    if verbose:
        say("\n" + (f"{winner} wins!" if winner else "It's a draw."))
    return {
        "winner": winner,
        "moves": moves,
        "x": {"name": x_agent.name, "nodes": x_agent.total_nodes, "time": x_agent.total_time},
        "o": {"name": o_agent.name, "nodes": o_agent.total_nodes, "time": o_agent.total_time},
        "final_state": state,
    }
