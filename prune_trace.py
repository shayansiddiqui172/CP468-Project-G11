"""Pruning trace: lets Alpha-Beta record which branches it explored and which it cut,
so the text UI can show them (the PDF asks us to highlight pruned branches).

How Person B's Alpha-Beta uses it (all calls are optional and cheap):

    trace = PruneTrace(max_depth=2)          # keep the picture small; 2-3 is plenty
    node = trace.root                        # at the top of the search
    ...
    child = trace.open(node, move, alpha, beta)   # entering a child (returns None if too deep)
    ...                                           # recurse with `child` as the parent
    trace.close(child, value)                     # leaving it with its value
    ...
    trace.cut(node, remaining_moves, alpha, beta) # when beta <= alpha: the moves you SKIP

All functions accept node=None and then do nothing, so deeper levels need no special casing.
"""


class TraceNode:
    def __init__(self, move, depth, alpha, beta):
        self.move = move
        self.depth = depth
        self.alpha = alpha
        self.beta = beta
        self.value = None
        self.children = []
        self.pruned = []          # moves that were skipped
        self.cut_at = None        # (alpha, beta) when the cut happened


class PruneTrace:
    def __init__(self, max_depth=2):
        self.max_depth = max_depth
        self.root = TraceNode(None, 0, float("-inf"), float("inf"))

    def open(self, parent, move, alpha=None, beta=None):
        if parent is None or parent.depth + 1 > self.max_depth:
            return None
        node = TraceNode(move, parent.depth + 1, alpha, beta)
        parent.children.append(node)
        return node

    def close(self, node, value):
        if node is not None:
            node.value = value

    def cut(self, node, skipped_moves, alpha=None, beta=None):
        if node is not None and skipped_moves:
            node.pruned.extend(skipped_moves)
            node.cut_at = (alpha, beta)

    def total_pruned(self):
        def count(node):
            return len(node.pruned) + sum(count(c) for c in node.children)
        return count(self.root)


def _fmt(x):
    if x is None:
        return "?"
    if x == float("inf"):
        return "+inf"
    if x == float("-inf"):
        return "-inf"
    return f"{x:g}"


def _show_move(move):
    return f"({move[0] + 1},{move[1] + 1})"


def render_trace(trace, who=""):
    """Return a text picture of the explored tree. Skipped branches are marked with [PRUNED]."""
    out = [f"Alpha-Beta search tree {who}(top {trace.max_depth} levels; value = best outcome found)"]
    root = trace.root
    out.append(f"root  value={_fmt(root.value)}")

    def walk(node, prefix):
        items = [("child", c) for c in node.children]
        if node.pruned:
            items.append(("pruned", None))
        for i, (kind, child) in enumerate(items):
            last = i == len(items) - 1
            branch = "`-- " if last else "|-- "
            nxt = prefix + ("    " if last else "|   ")
            if kind == "child":
                out.append(f"{prefix}{branch}{_show_move(child.move)}  value={_fmt(child.value)}")
                walk(child, nxt)
            else:
                moves = ", ".join(_show_move(m) for m in node.pruned)
                a, b = node.cut_at
                out.append(f"{prefix}{branch}[PRUNED] {moves}   (alpha={_fmt(a)} >= beta={_fmt(b)})")

    walk(root, "")
    out.append(f"branches pruned in this view: {trace.total_pruned()}")
    return "\n".join(out)
