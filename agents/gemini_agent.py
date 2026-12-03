
import json
import os
import random
import urllib.request

from agents.base import Agent


class GeminiAgent(Agent):
    name = "gemini"

    def __init__(self, model="gemini-3.5-flash-lite"):
        super().__init__()
        self.model = model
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

        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("Set GEMINI_API_KEY first")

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
            "generationConfig": {
                "temperature": 0,
                "responseMimeType": "application/json",
                "maxOutputTokens": 512
            }
        }

        url = (
            "https://generativelanguage.googleapis.com/"
            f"v1beta/models/{self.model}:generateContent"
        )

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
            with urllib.request.urlopen(request, timeout=30) as response:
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
