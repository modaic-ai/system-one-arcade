"""Round-robin decision model evaluation using an external crforge installation."""

import argparse
import itertools
import json
import math
import os
import random
import statistics
import time
import urllib.request
from collections import Counter
from pathlib import Path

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


def ratings(games):
    """Regularized Bradley-Terry fit in log odds, converted to Elo."""
    names = sorted({name for game in games for name in game["players"]})
    strength = dict.fromkeys(names, 0.0)
    counts = Counter(name for game in games for name in game["players"])
    penalty = 0.25
    step = 1 / (penalty + max(counts.values()) / 2)
    for _ in range(1000):
        gradient = {name: -penalty * strength[name] for name in names}
        for game in games:
            a, b = game["players"]
            error = game["score"] - 1 / (1 + math.exp(strength[b] - strength[a]))
            gradient[a] += error
            gradient[b] -= error
        if max(map(abs, gradient.values())) < 1e-7:
            break
        for name in names:
            strength[name] += step * gradient[name]
    return {
        name: round(1500 + value * 400 / math.log(10), 1)
        for name, value in strength.items()
    }


def snapshot(env, obs, mask, elapsed):
    s = env.schema

    def name(index):
        return env.vector.vocabulary[int(index)] if index >= 0 else None

    hand = [name(i) for i in s.field(obs, "hand_card")]
    units = []
    for entity in s.entities(obs):

        def read(key):
            return int(entity[s.entity[key]])

        units.append(
            [
                read("side"),
                name(read("row")),
                read("hp"),
                round(read("x") / s.tile_units, 2),
                round(read("y") / s.tile_units, 2),
            ]
        )
    state = {
        "elapsed_ms": elapsed,
        "own_side": 0,
        "coordinates": "zero-based tiles, own side at low y, -1 HP unknown",
        "elixir": (s.field(obs, "elixir") - s.field(obs, "elixir_reserved")) / 10000,
        "hand": hand,
        "costs": s.field(obs, "hand_cost").tolist(),
        "entities [side,name,hp,x,y]": units,
    }
    # Bound the number of choices while covering the available grid for each slot.
    legal = {}
    for action in range(1, s.first_ability):
        if mask[action]:
            slot, x, y = s.decode(action)
            legal.setdefault(str(slot), []).append((action, f"{x},{y}"))
    candidates = {}
    for slot, options in legal.items():
        count = min(48, len(options))
        for i in range(count):
            action, tile = options[round(i * (len(options) - 1) / max(1, count - 1))]
            candidates.setdefault(tile, {})[slot] = action
    return state, candidates


def predict(model, state, candidates):
    slots = sorted({slot for choices in candidates.values() for slot in choices})

    def choice(prompt, criteria):
        return {"type": "choice", "instructions": prompt, "criteria": criteria}

    questions = {
        "should_play": {
            "type": "noul",
            "instructions": "Should you play now to maximize your chance of winning?",
        },
        "card_slot": choice(
            "Which playable hand slot is best?",
            {slot: state["hand"][int(slot)] for slot in slots},
        ),
        "pos_slot": choice(
            "Which tile is best for that play?",
            {
                tile: "Available slots " + ", ".join(options)
                for tile, options in candidates.items()
            },
        ),
        "sleep_ms": choice(
            "How long until you need to reconsider?",
            {str(t): f"{t} ms" for t in SLEEPS},
        ),
    }
    body = {
        "model": model,
        "state": json.dumps(state, separators=(",", ":")),
        "questions": questions,
    }
    request = urllib.request.Request(
        "https://modaic.dev/api/v1/systemone",
        data=json.dumps(body).encode(),
        headers={
            "Authorization": "Bearer " + os.environ["MODAIC_API_KEY"],
            "Content-Type": "application/json",
        },
    )
    start = time.monotonic()
    with urllib.request.urlopen(request, timeout=45) as response:
        result = json.load(response)
    latency = round((time.monotonic() - start) * 1000, 2)
    answers = result["answers"]
    sleep = int(answers["sleep_ms"]["choice"])
    if sleep not in SLEEPS:
        raise ValueError("Invalid scheduling response")
    action = 0
    if answers["should_play"]["noul"] >= 0.5:
        card = answers["card_slot"]["probabilities"]
        position = answers["pos_slot"]["probabilities"]
        _, action = max(
            (card[slot] * position[tile], action)
            for tile, options in candidates.items()
            for slot, action in options.items()
        )
    return (
        action,
        sleep,
        {"latency_ms": latency, "tokens": result["usage"]["input_tokens"]},
    )


def play(env, match, rng, log, decide=predict):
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
            state, candidates = snapshot(env, obs[seat], mask, elapsed)
            if not candidates:
                continue
            if model in ("random", "wait"):
                options = [a for moves in candidates.values() for a in moves.values()]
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", nargs="+")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--install")
    parser.add_argument("--tables")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    matches = list(schedule(args.models, args.seed))
    if not args.out:
        print(json.dumps(matches, indent=2))
        return
    if not args.install or not args.tables:
        parser.error("Supply --install and --tables to run matches")
    if set(args.models) - {"random", "wait"} and not os.getenv("MODAIC_API_KEY"):
        parser.error("Set MODAIC_API_KEY for hosted models")
    from crforge_env import ClashParallelEnv, LadderConfig

    args.out.mkdir(parents=True, exist_ok=False)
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

                    log({**match, "cards": deck, "tables": env.vector.content_sha})
                    game = play(env, match, random.Random(match["seed"]), log)
                    games.append(game)
                    print(json.dumps(game), file=results, flush=True)
                    print(game, flush=True)
            finally:
                env.close()
    report = {}
    for name, elo in sorted(ratings(games).items(), key=lambda item: -item[1]):
        calls = usage[name]
        report[name] = {
            "elo": elo,
            "requests": len(calls),
            "input_tokens": sum(c["tokens"] for c in calls),
            "p50_ms": statistics.median(c["latency_ms"] for c in calls)
            if calls
            else None,
        }
    summary = json.dumps(report, indent=2)
    (args.out / "leaderboard.json").write_text(summary + "\n")
    print(summary)


if __name__ == "__main__":
    main()
