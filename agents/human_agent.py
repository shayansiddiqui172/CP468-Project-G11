"""Human player: types a move as 'row col' (numbers start at 1)."""
from agents.base import Agent


class HumanAgent(Agent):
    name = "human"

    def __init__(self, read=input, say=print):
        super().__init__()
        self._read = read     # injectable so tests can feed moves without a keyboard
        self._say = say

    def choose_move(self, state):
        self.begin_move()
        legal = set(state.legal_moves())
        while True:
            text = self._read(f"{state.to_move}, your move (row col, 1-{state.n}): ").strip()
            parts = text.replace(",", " ").split()
            if len(parts) == 2 and all(p.lstrip("-").isdigit() for p in parts):
                move = (int(parts[0]) - 1, int(parts[1]) - 1)
                if move in legal:
                    return move
                self._say("That square is taken or off the board. Try again.")
            else:
                self._say("Type two numbers, like: 2 3")
