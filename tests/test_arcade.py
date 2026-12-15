import csv
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from system_one_arcade.cli import main
from system_one_arcade import providers
from system_one_arcade.pacman.runner import episode
from system_one_arcade.clash.ratings import ratings


class FakeEnv:
    @property
    def unwrapped(self):
        return self

    def get_action_meanings(self):
        return ["NOOP", "LEFT"]

    def reset(self, seed):
        self.actions = []
        return seed, {}

    def step(self, action):
        self.actions.append(action)
        return 0, action * 10, len(self.actions) == 3, False, {}


class ArcadeTests(unittest.TestCase):
    def test_termination_and_limit(self):
        env = FakeEnv()
        log = []
        result = episode(env, "agent", 4, 10, log.append, lambda *args: ("LEFT", {}))
        self.assertEqual(result["outcome"], "game_over")
        self.assertEqual(result["score"], 30)
        self.assertEqual(len(log), 3)
        result = episode(env, "wait", 4, 2, log.append)
        self.assertEqual(result["outcome"], "step_limit")
        self.assertEqual(env.actions, [0, 0])

    @patch.dict(os.environ, {}, clear=True)
    def test_schedule_only(self):
        with redirect_stdout(io.StringIO()) as output:
            main(["pacman", "a", "b", "--episodes", "2"])
        self.assertEqual(
            [s["seed"] for s in json.loads(output.getvalue())["schedule"]],
            [42, 42, 43, 43],
        )

    @patch.dict(os.environ, {"AI_GATEWAY_API_KEY": "test"})
    @patch("urllib.request.urlopen")
    def test_gateway_translation(self, post):
        post.return_value = io.BytesIO(
            json.dumps(
                {
                    "answers": [
                        {
                            "name": "play",
                            "type": "choice",
                            "probabilities": [{"value": "wait", "probability": 1}],
                        }
                    ]
                }
            ).encode()
        )
        result, _ = providers.request(
            {
                "model": "vercel:provider/m",
                "state": "state",
                "questions": {
                    "play": {"instructions": "Pick", "criteria": {"wait": "Wait"}}
                },
            }
        )
        self.assertEqual(result["answers"]["play"]["choice"], "wait")
        self.assertEqual(json.loads(post.call_args.args[0].data)["model"], "provider/m")

    def test_historical_ratings(self):
        root = Path(__file__).resolve().parents[1] / "results/clash/joint-v3"
        games = json.loads((root / "matches-all.json").read_text())
        with (root / "results-all.csv").open() as f:
            expected = {row["model"]: float(row["elo"]) for row in csv.DictReader(f)}
        self.assertEqual(len(games), 182)
        self.assertEqual(ratings(games), expected)

    @unittest.skipUnless(os.getenv("TEST_BROWSER"), "Requires the browser simulator")
    def test_browser_repeatability(self):
        from system_one_arcade.pacman.browser import BrowserGame

        for variant in ("pacman", "ms-pacman"):
            with BrowserGame(
                os.getenv("PACMAN_DIR", ".simulators/pacman"), variant, 4
            ) as env:
                frame, _ = env.reset(42)
                self.assertTrue(frame.startswith("data:image/png;base64,"))
                self.assertEqual(len(env.actions), 5)
                self.assertNotEqual(frame, env.step(0)[0])
            with BrowserGame(
                os.getenv("PACMAN_DIR", ".simulators/pacman"), variant, 4
            ) as other:
                self.assertEqual(frame, other.reset(42)[0])

    @unittest.skipUnless(os.getenv("TEST_ALE"), "Install the pacman extra")
    def test_ale(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            for variant in ("pacman", "ms-pacman"):
                out = Path(tmp) / variant
                with (
                    patch(
                        "system_one_arcade.providers.request",
                        return_value=(
                            {
                                "answers": {"move": {"choice": "NOOP"}},
                                "usage": {"input_tokens": 4},
                            },
                            3,
                        ),
                    ) as ask,
                    patch.dict(os.environ, {"MODAIC_API_KEY": "test"}),
                ):
                    main(
                        [
                            "pacman",
                            "fake",
                            "wait",
                            "--engine",
                            "ale",
                            "--variant",
                            variant,
                            "--episodes",
                            "1",
                            "--max-steps",
                            "2",
                            "--out",
                            str(out),
                        ]
                    )
                self.assertEqual(ask.call_count, 2)
                self.assertTrue(
                    ask.call_args.args[0]["state"]["screen"][0]["image_url"][
                        "url"
                    ].startswith("data:image/png;base64,")
                )
                rows = json.loads((out / "leaderboard.json").read_text())
                self.assertEqual(rows["fake"]["mean_score"], rows["wait"]["mean_score"])
                self.assertEqual(rows["fake"]["requests"], 2)
                self.assertNotIn("base64", (out / "episode-0.jsonl").read_text())
                self.assertIn("fake", (out / "report.md").read_text())
