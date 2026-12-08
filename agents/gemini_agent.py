"""Gemini LLM agent (Person D).

Sends the board and the legal moves to the Gemini API and plays the move in the reply.
Settings (model, endpoint, timeout, generation settings) are in gemini_config.json.
The API key is read from an environment variable and is never stored in a file.

Pseudocode:

    choose_move(state):
        prompt = board size, win length, board, legal moves, "reply with JSON {row, col}"
        reply  = call the Gemini API with prompt
        if the call fails, the reply cannot be read, or the move is illegal:
            count a fallback and return a random legal move
        return the move in the reply
"""
import json
import os
import random
import urllib.request
from pathlib import Path

from agents.base import Agent

CONFIG_FILE = Path(__file__).resolve().parent.parent / "gemini_config.json"


def load_config():
    with open(CONFIG_FILE, encoding="utf-8") as f:
        return json.load(f)


class GeminiAgent(Agent):
    name = "gemini"

    def __init__(self, model=None):
        super().__init__()
        self.config = load_config()
        self.model = model or self.config["model"]
        self.fallbacks = 0
        self.last_error = None
        self.rng = random.Random()

    def choose_move(self, state):
        self.begin_move()
        self.nodes_evaluated = 1
        self.last_error = None

        legal = state.legal_moves()
        if not legal:
            raise ValueError("No legal moves available")

        key = os.getenv(self.config["api_key_env"])
        if not key:
            raise RuntimeError(f"Set {self.config['api_key_env']} first")

        board = "\n".join(
            " ".join(state.board[r * state.n:(r + 1) * state.n])
            for r in range(state.n)
        )

        prompt = (
            f"Play Tic-Tac-Toe as {state.to_move}.\n"
            f"Board size: {state.n}x{state.n}.\n"
            f"Win condition: {state.k} in a row.\n"
            f"Board:\n{board}\n"
            f"Legal moves (zero-indexed): {legal}\n"
            "Choose the best legal move. "
            'Reply ONLY with JSON: {"row": 0, "col": 0}'
        )

        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": self.config["generationConfig"]
        }

        url = self.config["endpoint"].format(model=self.model)

        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": key
            },
            method="POST"
        )

        try:
            with urllib.request.urlopen(request, timeout=self.config["timeout_seconds"]) as response:
                result = json.load(response)

            parts = result["candidates"][0]["content"]["parts"]
            reply = "".join(part.get("text", "") for part in parts)
            data = json.loads(reply)

            move = (int(data["row"]), int(data["col"]))
            if move not in legal:
                raise ValueError("Gemini selected an illegal move")

            return move

        except Exception as error:
            self.last_error = str(error)
            self.fallbacks += 1
            return self.rng.choice(legal)
