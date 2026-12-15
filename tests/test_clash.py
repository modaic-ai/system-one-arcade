import io
import json
import os
import random
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from system_one_arcade.clash import runner as bench, tactics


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

    @patch(
        "system_one_arcade.clash.runner.snapshot",
        return_value=({}, {1: "Knight at 0,0"}),
    )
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
                "play": {"choice": "a1"},
                "sleep_ms": {"choice": "500"},
            },
            "usage": {"input_tokens": 99},
        }
        post.return_value = io.BytesIO(json.dumps(result).encode())
        action, delay, metrics = bench.predict(
            "example", {"hand": ["a", "b"]}, {1: "Knight at 1,1", 2: "Fireball at 2,2"}
        )
        self.assertEqual((action, delay, metrics["tokens"]), (1, 500, 99))
        questions = json.loads(post.call_args.args[0].data)["questions"]
        self.assertEqual(set(questions), {"play", "sleep_ms"})
        self.assertEqual(questions["play"]["criteria"]["a2"], "Fireball at 2,2")
        result["answers"]["play"]["choice"] = "wait"
        self.assertEqual(bench.decode(result, {1: "Knight"}, 1)[0], 0)
        result["answers"]["play"]["choice"] = "a2"
        with self.assertRaises(ValueError):
            bench.decode(result, {1: "Knight"}, 1)

    def test_guide_covers_both_decks(self):
        self.assertEqual(
            set(tactics.GUIDE), {card for deck in bench.DECKS.values() for card in deck}
        )

    def test_fixed_menu(self):
        tiles = [(32 * x + y + 1, x, y) for x in range(18) for y in range(32)]
        for name in tactics.GUIDE:
            menu = tactics.fixed_placements(name, tiles)
            self.assertEqual(len(menu), 12)
            self.assertFalse(any(menu.values()))
            self.assertEqual(
                list(menu), list(tactics.fixed_placements(name, tiles[::-1]))
            )
            self.assertEqual(list(tactics.fixed_placements(name, tiles[:1])), tiles[:1])
        self.assertIn(
            (32 * 14 + 26 + 1, 14, 26), tactics.fixed_placements("Fireball", tiles)
        )

    @patch("system_one_arcade.clash.runner.card_facts")
    @patch(
        "system_one_arcade.clash.tactics.spell_options",
        side_effect=AssertionError("aim assist used"),
    )
    def test_default_aim_independent_of_enemy(self, _, facts):
        facts.return_value = {
            "Fireball": SimpleNamespace(
                radius=2500, roll=0, damage=688, tower_damage=207
            )
        }
        fields = {
            "hand_card": [0],
            "hand_cost": SimpleNamespace(tolist=lambda: [4]),
            "elixir": 5000,
            "elixir_reserved": 0,
        }
        schema = SimpleNamespace(
            tile_units=1000,
            first_ability=577,
            play_delay_ticks=20,
            scales={"ms_per_tick": 50, "elixir_scale": 1000},
            field=lambda obs, key: fields[key],
            decode=lambda i: (0, *divmod(i - 1, 32)),
            entities=lambda obs: [obs],
            entity={k: i for i, k in enumerate("row side hp x y dx dy".split())},
        )
        env = SimpleNamespace(
            schema=schema,
            vector=SimpleNamespace(
                vocabulary=["Fireball", "Knight"], content_sha="test"
            ),
        )
        menus = []
        for x, y, dy in [(3500, 25000, -250), (13000, 12000, 0)]:
            state, menu = bench.snapshot(
                env, [1, 1, 700, x, y, 0, dy], [True] * 577, 1000
            )
            menus.append(list(menu.items()))
            self.assertIn("12 tiles/s", state["cards"]["Fireball"])
            self.assertNotIn(
                "projected", json.dumps(bench.payload("test", state, menu))
            )
        self.assertEqual(menus[0], menus[1])
        self.assertEqual(len(menus[0]), 12)

    def test_fireball_leads_and_keeps_static_option(self):
        spell = SimpleNamespace(radius=2500, roll=0, hits_air=True, damage=688)
        moving = tactics.Enemy("HogRider", 630, 4.5, 17.5, 0, -2)
        options = [(1, 4, 17), (2, 4, 13), (3, 15, 8)]
        menu = tactics.placements("Fireball", spell, options, [moving], 1.25, 1000)
        self.assertEqual(set(menu), set(options[:2]))
        self.assertIn("projected", menu[options[1]])
        self.assertIn("if stationary", menu[options[0]])

    def test_cluster_and_tower(self):
        spell = SimpleNamespace(radius=2500, roll=0, hits_air=True, damage=688)
        targets = [
            tactics.Enemy(n, 100, x, 25.5, 0, 0)
            for n, x in [("PrincessTower", 3.5), ("Musketeer", 7.5)]
        ]
        options = [(1, 3, 25), (2, 5, 25), (3, 7, 25)]
        menu = tactics.placements("Fireball", spell, options, targets, 1.25, 1000)
        self.assertEqual(next(iter(menu)), options[1])
        self.assertIn("Musketeer", menu[options[1]])
        self.assertIn("PrincessTower", menu[options[1]])

    def test_log_only_hits_forward_ground_targets(self):
        spell = SimpleNamespace(radius=1950, roll=10100, hits_air=False, damage=268)
        targets = [
            tactics.Enemy("Knight", 500, 4.5, 16, 0, 0),
            tactics.Enemy("Flying", 300, 4.5, 15, 0, 0, True),
        ]
        options = [(1, 4, 9), (2, 4, 17), (3, 14, 9)]
        menu = tactics.placements("Log", spell, options, targets, 1.25, 1000)
        self.assertEqual(list(menu), options[:1])
        self.assertNotIn("Flying", menu[options[0]])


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
