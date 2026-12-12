import io
import json
import os
import random
import unittest
from unittest.mock import patch
from types import SimpleNamespace

import bench


class Fixture:
    possible_agents = ("a", "b")
    schema = SimpleNamespace(
        field=lambda obs, field: [obs], decode=lambda action: (0, 0, 0)
    )

    def __init__(self, stale=False, fault=False):
        self.stale = stale
        self.fault = fault
        self.steps = []

    def reset(self, seed):
        obs = {
            seat: int(self.stale and bool(self.steps)) for seat in self.possible_agents
        }
        info = {
            seat: {"action_mask": [True, True], "crowns": 0}
            for seat in self.possible_agents
        }
        return obs, info

    def step(self, actions):
        self.steps.append(actions)
        obs, info = self.reset(0)
        return (
            obs,
            {"a": 1, "b": -1},
            dict.fromkeys(self.possible_agents, len(self.steps) == 2),
            dict.fromkeys(self.possible_agents, self.fault),
            info,
        )


class Evaluation(unittest.TestCase):
    def test_pairings(self):
        games = list(bench.schedule(list("abcdefgh"), 42))
        self.assertEqual(len(games), 56)
        for one, two in zip(games[::2], games[1::2]):
            self.assertEqual(one["players"], two["players"][::-1])
            self.assertNotEqual(one["deck"], two["deck"])

    def test_ratings(self):
        game = {"players": ["a", "b"], "score": 1}
        result = bench.ratings([game])
        self.assertGreater(result["a"], 1500)
        self.assertEqual(sum(result.values()), 3000)
        self.assertEqual(bench.ratings([game, dict(game, score=0)])["a"], 1500)

    @patch("bench.snapshot", return_value=({}, {"0,0": {"0": 1}}))
    def test_clock(self, _):
        match = {"players": ["one", "two"], "seed": 42}
        for stale in [False, True]:
            env = Fixture(stale=stale)
            game = bench.play(
                env, match, random.Random(1), dict, lambda *args: (1, 500, {})
            )
            self.assertEqual(env.steps, [{}, {} if stale else {"a": 1, "b": 1}])
            self.assertEqual(game["score"], 1)
        with self.assertRaises(RuntimeError):
            bench.play(
                Fixture(fault=True),
                match,
                random.Random(1),
                dict,
                lambda *args: (1, 500, {}),
            )

    @patch.dict(os.environ, {"MODAIC_API_KEY": "fixture"})
    @patch("urllib.request.urlopen")
    def test_legal_pair(self, post):
        result = {
            "answers": {
                "should_play": {"noul": 0.8},
                "card_slot": {"probabilities": {"0": 0.8, "1": 0.2}},
                "pos_slot": {"probabilities": {"1,1": 0.4, "2,2": 0.6}},
                "sleep_ms": {"choice": "500"},
            },
            "usage": {"input_tokens": 99},
        }
        post.return_value = io.BytesIO(json.dumps(result).encode())
        action, delay, metrics = bench.predict(
            "example", {"hand": ["a", "b"]}, {"1,1": {"0": 1}, "2,2": {"1": 2}}
        )
        self.assertEqual((action, delay, metrics["tokens"]), (1, 500, 99))
        self.assertEqual(len(json.loads(post.call_args.args[0].data)["questions"]), 4)


@unittest.skipUnless(os.getenv("CRFORGE_INSTALL"), "Requires crforge Java build")
class Integration(unittest.TestCase):
    def test_synthetic_match(self):
        from crforge_env import ClashParallelEnv

        match = next(bench.schedule(["random", "wait"], 42))
        deck = bench.DECKS[match["deck"]]
        env = ClashParallelEnv(
            deck,
            deck,
            install=os.environ["CRFORGE_INSTALL"],
            engine="synthetic",
            synthetic_episode_steps=8,
        )
        try:
            # Synthetic observations carry placeholder IDs without a name table.
            env.vector.vocabulary = [str(i) for i in range(env.vector.vocabulary_size)]
            events = []
            result = bench.play(env, match, random.Random(42), events.append)
            self.assertEqual(result["duration_ms"], 2000)
            self.assertEqual(len([e for e in events if "actions" in e]), 8)
        finally:
            env.close()
