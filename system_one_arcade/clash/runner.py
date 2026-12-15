"""Round-robin decision model evaluation using an external crforge installation."""

import itertools
import json
import os
import random
from .ratings import ratings

from .. import providers, report
from .tactics import (
    ASSISTED,
    PROTOCOL,
    TABLE_HASH,
    Enemy,
    card_facts,
    fixed_placements,
    placements,
    reference,
)

DECKS = {
    "cycle": [
        "HogRider",
        "Musketeer",
        "Fireball",
        "Cannon",
        "IceGolemite",
        "Log",
        "Skeletons",
        "IceSpirits",
    ],
    "starter": [
        "Giant",
        "Musketeer",
        "MiniPekka",
        "Fireball",
        "Knight",
        "Archer",
        "Arrows",
        "Zap",
    ],
}
STEP_MS = 250
SLEEPS = (250, 500, 1000, 2000, 4000)


def schedule(models, seed):
    if len(set(models)) != len(models) or len(models) < 2:
        raise ValueError("Provide at least two distinct model IDs")
    for i, (a, b) in enumerate(itertools.combinations(models, 2)):
        for j, deck in enumerate(DECKS):
            seats = [a, b] if (i + j) % 2 == 0 else [b, a]
            yield {"players": seats, "deck": deck, "seed": seed + 2 * i + j}


def snapshot(env, obs, mask, elapsed, protocol=PROTOCOL):
    s = env.schema
    scale = s.tile_units
    hand = [
        env.vector.vocabulary[int(i)] if i >= 0 else None
        for i in s.field(obs, "hand_card")
    ]
    legal = {}
    for action in range(1, s.first_ability):
        if mask[action]:
            slot, x, y = s.decode(action)
            legal.setdefault(slot, []).append((action, x, y))
    if not legal:
        return {}, {}
    facts = card_facts(env.vector)
    pinned = (
        bool(facts)
        and env.vector.content_sha == TABLE_HASH
        and env.vector.metadata["config"]["level"] == 11
    )
    delay = (STEP_MS + s.play_delay_ticks * s.scales["ms_per_tick"]) / 1000
    units, enemies = [], []
    for entity in s.entities(obs):

        def read(key, entity=entity):
            return int(entity[s.entity[key]])

        row = read("row")
        if row < 0:
            continue
        name = env.vector.vocabulary[row]
        x, y = read("x") / scale, read("y") / scale
        vx, vy = (read(k) * 1000 / STEP_MS / scale for k in ("dx", "dy"))
        side, hp = read("side"), read("hp")
        units.append([side, name, hp, *[round(n, 2) for n in (x, y, vx, vy)]])
        if protocol == ASSISTED and side == 1 and hp > 0:
            enemies.append(
                Enemy(name, hp, x, y, vx, vy, bool(read("flags") & s.flags["air"]))
            )
    state = {
        "elapsed_ms": elapsed,
        "coordinates": "18x32 tiles. You are side 0, moving toward high y. Tile x,y centers at x+0.5,y+0.5. Velocity in tiles/s. -1 HP unknown.",
        "elixir": (s.field(obs, "elixir") - s.field(obs, "elixir_reserved"))
        / s.scales["elixir_scale"],
        "hand": hand,
        "costs": s.field(obs, "hand_cost").tolist(),
        "play_delay_s": delay,
        "cards": {
            name: reference(name, facts[name], scale, pinned)
            for name in hand
            if name in facts
        },
        "entities [side,name,hp,x,y,vx,vy]": units,
    }
    if protocol == PROTOCOL:
        for name, speed in (("Fireball", 12), ("Arrows", 22), ("Log", 4)):
            if name in state["cards"]:
                motion = "rolls" if name == "Log" else "flies from (9,3)"
                state["cards"][name] += f" After delay, {motion} at {speed} tiles/s."
    candidates = {}
    for slot, options in legal.items():
        name = hand[slot]
        menu = (
            placements(name, facts.get(name), options, enemies, delay, scale)
            if protocol == ASSISTED
            else fixed_placements(name, options)
        )
        for (action, x, y), hint in menu.items():
            candidates[action] = f"{name} at {x},{y}" + (f" ({hint})" if hint else "")
    return state, candidates


def payload(model, state, candidates):
    questions = {
        "play": {
            "type": "choice",
            "instructions": "Choose one complete Clash Royale play to win. Destroy the enemy King Tower or take more towers. Defend threats, spend elixir efficiently, and avoid activating their King unnecessarily."
            + (
                " Target estimates assume constant movement and can miss."
                if any("projected:" in c for c in candidates.values())
                else ""
            ),
            "criteria": {
                "wait": "Save elixir and reassess",
                **{f"a{a}": desc for a, desc in candidates.items()},
            },
        },
        "sleep_ms": {
            "type": "choice",
            "instructions": "How long until you need to reconsider?",
            "criteria": {str(t): f"{t} ms" for t in SLEEPS},
        },
    }
    return {
        "model": model,
        "state": json.dumps(state, separators=(",", ":")),
        "questions": questions,
    }


def predict(model, state, candidates):
    result, latency = providers.request(payload(model, state, candidates))
    if any(a.get("type") == "refusal" for a in result["answers"].values()):
        sleep = result["answers"].get("sleep_ms", {}).get("choice") or 1000
        delay = int(sleep) if int(sleep) in SLEEPS else 1000
        return (
            0,
            delay,
            {
                "refused": True,
                "tokens": result["usage"]["input_tokens"],
                "latency_ms": latency,
            },
        )
    return decode(result, candidates, latency)


def decode(result, candidates, latency):
    answers = result["answers"]
    sleep = int(answers["sleep_ms"]["choice"])
    if sleep not in SLEEPS:
        raise ValueError("Invalid scheduling response")
    choice = answers["play"]["choice"]
    actions = {f"a{a}": a for a in candidates}
    actions["wait"] = 0
    if choice not in actions:
        raise ValueError("Invalid play choice")
    action = actions[choice]
    return (
        action,
        sleep,
        {"latency_ms": latency, "tokens": result["usage"]["input_tokens"]},
    )


def play(env, match, rng, log, decide=predict, *, protocol=PROTOCOL):
    obs, info = env.reset(seed=match["seed"])
    seats = env.possible_agents
    pending = {}
    wake = dict.fromkeys(seats, 0)
    elapsed = 0
    while True:
        actions = {}
        for seat, model in zip(seats, match["players"], strict=True):
            mask = info[seat]["action_mask"]
            if seat in pending:
                action, slot, card = pending.pop(seat)
                if (
                    mask[action]
                    and env.schema.field(obs[seat], "hand_card")[slot] == card
                ):
                    actions[seat] = action
                else:
                    log({"ms": elapsed, "seat": seat, "stale": action})
            if elapsed < wake[seat] or seat in actions:
                continue
            state, candidates = snapshot(env, obs[seat], mask, elapsed, protocol)
            if not candidates:
                continue
            if model in ("random", "wait"):
                options = list(candidates)
                action = rng.choice(options) if model == "random" else 0
                delay, metrics = 500, {}
            else:
                action, delay, metrics = decide(model, state, candidates)
            if action:
                slot, _, _ = env.schema.decode(action)
                pending[seat] = (
                    action,
                    slot,
                    int(env.schema.field(obs[seat], "hand_card")[slot]),
                )
            wake[seat] = elapsed + delay
            log(
                {
                    "ms": elapsed,
                    "seat": seat,
                    "model": model,
                    "chosen": action,
                    "play": candidates.get(action, "wait"),
                    "sleep_ms": delay,
                    **metrics,
                }
            )
        log({"ms": elapsed, "actions": actions})
        obs, rewards, done, truncated, info = env.step(actions)
        elapsed += STEP_MS
        if any(truncated.values()):
            raise RuntimeError(f"Aborted match: {info[seats[0]].get('fault')}")
        if all(done.values()):
            return {
                **match,
                "score": (1 + rewards[seats[0]]) / 2,
                "duration_ms": elapsed,
                "crowns": [info[s]["crowns"] for s in seats],
            }


def configure(parser):
    parser.add_argument("--install", default=os.getenv("CRFORGE_INSTALL"))
    parser.add_argument("--tables", default=os.getenv("TABLES"))
    parser.add_argument("--protocol", choices=(PROTOCOL, ASSISTED), default=PROTOCOL)


def run(args):
    matches = list(schedule(args.models, args.seed))
    if args.out:
        if not args.install or not args.tables:
            raise ValueError("Supply --install and --tables to run matches")
        from crforge_env import ClashParallelEnv, LadderConfig

    if not report.begin(args, args.protocol, matches, step_ms=STEP_MS, decks=DECKS):
        return
    games = []
    usage = {name: [] for name in args.models}
    with (args.out / "matches.jsonl").open("w") as results:
        for i, match in enumerate(matches):
            deck = DECKS[match["deck"]]
            env = ClashParallelEnv(
                deck,
                deck,
                install=args.install,
                tables=args.tables,
                config=LadderConfig(decision_ticks=5),
            )
            try:
                with (args.out / f"game-{i}.jsonl").open("w") as trace:

                    def log(event):
                        if "tokens" in event:
                            usage[event["model"]].append(event)
                        print(json.dumps(event), file=trace)

                    log(
                        {
                            **match,
                            "protocol": args.protocol,
                            "cards": deck,
                            "tables": env.vector.content_sha,
                        }
                    )
                    game = play(
                        env,
                        match,
                        random.Random(match["seed"]),
                        log,
                        protocol=args.protocol,
                    )
                    report.write_json(args.out / f"game-{i}.json", game)
                    games.append(game)
                    print(json.dumps(game), file=results, flush=True)
                    print(game, flush=True)
            finally:
                env.close()
    rows = {}
    for name, elo in sorted(ratings(games).items(), key=lambda item: -item[1]):
        points = [
            g["score"] if g["players"][0] == name else 1 - g["score"]
            for g in games
            if name in g["players"]
        ]
        rows[name] = dict(
            elo=elo,
            wins=points.count(1),
            losses=points.count(0),
            draws=points.count(0.5),
            **report.usage(usage[name]),
        )
    report.finish(args.out, rows)
