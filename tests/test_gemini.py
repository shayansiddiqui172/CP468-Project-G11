"""Gemini agent tests. The API is replaced by a stand-in, so no key or internet is needed."""
import io
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.gemini_agent import GeminiAgent, load_config
from game import GameState


def reply(text):
    body = {"candidates": [{"content": {"parts": [{"text": text}]}}]}
    return io.BytesIO(json.dumps(body).encode("utf-8"))


class GeminiTests(unittest.TestCase):
    def ask(self, text):
        agent = GeminiAgent()
        env = {load_config()["api_key_env"]: "dummy"}
        with mock.patch.dict(os.environ, env), \
                mock.patch("urllib.request.urlopen", return_value=reply(text)) as send:
            move = agent.choose_move(GameState(3))
        return agent, move, send

    def test_request_uses_the_config_file(self):
        config = load_config()
        agent, move, send = self.ask('{"row": 1, "col": 1}')
        self.assertEqual(move, (1, 1))
        self.assertEqual(agent.fallbacks, 0)
        request = send.call_args[0][0]
        self.assertIn(config["model"], request.full_url)
        self.assertEqual(json.loads(request.data)["generationConfig"], config["generationConfig"])
        self.assertEqual(send.call_args[1]["timeout"], config["timeout_seconds"])

    def test_bad_reply_becomes_a_counted_random_move(self):
        agent, move, _ = self.ask('{"row": 9, "col": 9}')
        self.assertIn(move, GameState(3).legal_moves())
        self.assertEqual(agent.fallbacks, 1)


if __name__ == "__main__":
    unittest.main()
