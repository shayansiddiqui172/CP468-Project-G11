"""Draws the Minimax, Alpha-Beta and Expectiminimax game trees for one position.

    python game_trees.py                 # writes three PNG files to results/trees/
    python game_trees.py --out folder    # needs matplotlib

All three trees start from the same endgame (X to move, three empty squares), small
enough to read. Rows and columns are numbered from 1. Values are for X: +1 win,
0 draw, -1 loss.
"""
import argparse
from pathlib import Path

from agents.alphabeta_agent import AlphaBetaAgent
from agents.expectiminimax_agent import ExpectiminimaxAgent
from game import GameState

# X: (2,1), (3,1), (3,3)    O: (2,2), (2,3), (3,2)    0-indexed moves, X first
MOVES = [(1, 0), (1, 1), (2, 0), (1, 2), (2, 2), (2, 1)]


class Node:
    def __init__(self, kind, value=None, edge="", children=(), text=None):
        self.kind = kind              # "max", "min", "chance", "end" or "pruned"
        self.value = value
        self.edge = edge              # label on the line from the parent
        self.children = list(children)
        self.text = text if text is not None else ("" if value is None else f"{round(value, 3):g}")


def position():
    state = GameState(3)
    for move in MOVES:
        state = state.apply(move)
    return state


def square(move):
    return f"({move[0] + 1},{move[1] + 1})"


def minimax_tree(state, me, edge=""):
    if state.is_terminal():
        return Node("end", state.utility(me), edge)
    children = [minimax_tree(state.apply(m), me, square(m)) for m in state.legal_moves()]
    mine = state.to_move == me
    value = (max if mine else min)(c.value for c in children)
    return Node("max" if mine else "min", value, edge, children)


def alphabeta_tree(state):
    """The tree the real Alpha-Beta agent explored, taken from its pruning trace."""
    agent = AlphaBetaAgent(trace_depth=len(state.legal_moves()))
    agent.choose_move(state)

    def convert(traced, board, edge):
        if board.is_terminal():
            return Node("end", traced.value, edge)
        children = [convert(c, board.apply(c.move), square(c.move)) for c in traced.children]
        children += [Node("pruned", edge=square(m), text="pruned") for m in traced.pruned]
        kind = "max" if board.to_move == state.to_move else "min"
        node = Node(kind, traced.value, edge, children)
        if traced.pruned:                 # the search stopped early: only a bound is known
            node.text = ("≤ " if kind == "min" else "≥ ") + node.text
        return node

    return convert(agent.trace.root, state, "")


def expectiminimax_tree(state, slip=0.2):
    """MAX, then one CHANCE node per target square, then every square the mark can land on."""
    me = state.to_move
    agent = ExpectiminimaxAgent(slip=slip, max_depth=None)
    chance_nodes = []
    for target in state.legal_moves():
        outcomes, expected = [], 0.0
        for landed, (p, after) in zip(state.legal_moves(), state.chance_outcomes(target, slip)):
            if after.is_terminal():
                kind, value = "end", after.utility(me)
            else:                         # the opponent's best result is our worst
                agent.choose_move(after)
                kind, value = "min", -max(agent.move_values.values())
            outcomes.append(Node(kind, value, f"{square(landed)}\np={p:.2f}"))
            expected += p * value
        chance_nodes.append(Node("chance", expected, "aim " + square(target), outcomes))
    return Node("max", max(c.value for c in chance_nodes), "", chance_nodes)


def draw(root, state, title, note, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    places, leaves = {}, [0]

    def place(node, depth):
        if node.children:
            xs = [place(c, depth + 1) for c in node.children]
            x = (xs[0] + xs[-1]) / 2
        else:
            x = leaves[0]
            leaves[0] += 1
        places[node] = (x, -depth)
        return x

    place(root, 0)
    height = -min(y for _, y in places.values())
    fig, ax = plt.subplots(figsize=(max(8, 1.35 * leaves[0]), 2.0 + 1.5 * height))
    markers = {"max": "^", "min": "v", "chance": "o", "end": "s", "pruned": "X"}

    for node, (x, y) in places.items():
        for child in node.children:
            cx, cy = places[child]
            cut = child.kind == "pruned"
            ax.plot([x, cx], [y, cy], color="gray" if cut else "black",
                    linestyle="--" if cut else "-", linewidth=1, zorder=1)
            ax.text(x + 0.6 * (cx - x), y + 0.6 * (cy - y), child.edge, ha="center", va="center",
                    fontsize=8, bbox={"facecolor": "white", "edgecolor": "none", "pad": 1}, zorder=2)
        ax.scatter([x], [y], marker=markers[node.kind], s=260, facecolor="white",
                   edgecolor="gray" if node.kind == "pruned" else "black", zorder=3)
        # beside a node with branches (so no line crosses the number), below a leaf
        offset, ha, va = ((12, 0), "left", "center") if node.children else ((0, -12), "center", "top")
        ax.annotate(node.text, (x, y), xytext=offset, textcoords="offset points", ha=ha, va=va,
                    fontsize=10, fontweight="bold", color="gray" if node.kind == "pruned" else "black")

    board = "\n".join(" ".join(state.board[r * 3:r * 3 + 3]) for r in range(3))
    ax.text(0.0, 1.0, f"{state.to_move} to move\n{board}", transform=ax.transAxes, ha="left", va="top",
            family="monospace", fontsize=11)
    ax.set_title(title)
    fig.text(0.5, 0.02, note, ha="center", fontsize=9)
    ax.set_ylim(-height - 0.55, 0.45)
    ax.axis("off")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Draw the three game trees")
    parser.add_argument("--out", default="results/trees")
    args = parser.parse_args(argv)
    try:
        import matplotlib  # noqa: F401
    except ImportError:
        raise SystemExit("game_trees.py needs matplotlib (pip install matplotlib).")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    state = position()
    key = "▲ MAX (X)   ▼ MIN (O)   ■ game over"
    trees = [
        ("minimax_tree.png", "Minimax", minimax_tree(state, state.to_move), key),
        ("alphabeta_tree.png", "Alpha-Beta pruning", alphabeta_tree(state),
         key + "   dashed = pruned (never searched)"),
        ("expectiminimax_tree.png", "Expectiminimax, slip 0.2", expectiminimax_tree(state),
         "▲ MAX (X)   ● CHANCE   ▼ MIN (O), searched to the end but not drawn   "
         "■ game over"),
    ]
    for filename, title, tree, note in trees:
        draw(tree, state, title, note, out / filename)
        print("Wrote", out / filename)


if __name__ == "__main__":
    main()
