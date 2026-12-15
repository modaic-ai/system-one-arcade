"""Rebuild the local tournament's decision traces as static replay data."""

import argparse
import json
from pathlib import Path

from .runner import DECKS, STEP_MS


def rebuild(env, path):
    events = [json.loads(line) for line in path.read_text().splitlines()]
    setup = events.pop(0)
    result = json.loads(path.with_suffix(".json").read_text())
    obs, info = env.reset(seed=setup["seed"])
    if setup["tables"] != env.vector.content_sha:
        raise ValueError("Simulator tables do not match this trace")
    seats = env.possible_agents
    s = env.schema
    frames, decisions, plays = [], [[], []], [[], []]

    def name(index):
        return env.vector.vocabulary[int(index)] if index >= 0 else "?"

    def capture():
        players = []
        for seat in seats:
            o = obs[seat]
            energy = (s.field(o, "elixir") - s.field(o, "elixir_reserved")) / 10000
            players.append(
                [
                    int(info[seat]["crowns"]),
                    round(energy, 2),
                    [name(i) for i in s.field(o, "hand_card")],
                ]
            )
        units = []
        for e in s.entities(obs[seats[0]]):
            uid, _, team, row, x, y, hp, maximum = map(int, e[:8])
            units.append(
                [
                    uid,
                    team,
                    name(row),
                    round(x / s.tile_units, 3),
                    round(y / s.tile_units, 3),
                    hp,
                    maximum,
                    int(e[s.entity["target"]]),
                ]
            )
        frames.append([players, units])

    capture()
    for event in events:
        ms = event["ms"]
        if "chosen" in event:
            i = seats.index(event["seat"])
            choice = event["chosen"]
            card = frames[-1][0][i][2][s.decode(choice)[0]] if choice else "Wait"
            decisions[i].append([ms, card, event.get("latency_ms")])
        if "actions" not in event:
            continue
        if ms != STEP_MS * (len(frames) - 1):
            raise ValueError("Missing step")
        for seat, action in event["actions"].items():
            if action:
                i = seats.index(seat)
                slot, x, y = s.decode(action)
                plays[i].append([ms, frames[-1][0][i][2][slot], x, y])
        obs, rewards, done, truncated, info = env.step(event["actions"])
        if any(truncated.values()):
            raise ValueError("Simulator fault")
        capture()
    if (
        not all(done.values())
        or (len(frames) - 1) * STEP_MS != result["duration_ms"]
        or [p[0] for p in frames[-1][0]] != result["crowns"]
        or (1 + rewards[seats[0]]) / 2 != result["score"]
    ):
        raise ValueError("Replay diverged from the recorded result")
    return dict(
        players=setup["players"],
        deck=setup["deck"],
        score=result["score"],
        step=STEP_MS,
        frames=frames,
        decisions=decisions,
        plays=plays,
    )


def main():
    from crforge_env import ClashParallelEnv, LadderConfig

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", required=True)
    parser.add_argument("--tables", required=True)
    parser.add_argument("--runs", type=Path, default=Path("runs/full"))
    parser.add_argument("--out", type=Path, default=Path("runs/view"))
    parser.add_argument("--native", type=Path, help="Also write crforge replay files")
    args = parser.parse_args()
    if args.native:
        args.native.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    games, envs = [], {}
    try:
        for path in sorted(args.runs.glob("*.jsonl"), key=lambda p: p.name.zfill(16)):
            if not path.with_suffix(".json").exists():
                continue
            try:
                with path.open() as f:
                    key = json.loads(next(f))["deck"]
                if key not in envs:
                    deck = DECKS[key]
                    envs[key] = ClashParallelEnv(
                        deck,
                        deck,
                        install=args.install,
                        tables=args.tables,
                        config=LadderConfig(arena="Arena1"),
                    )
                game = rebuild(envs[key], path)
                if args.native:
                    raw = envs[key].vector.replay_json(0)
                    (args.native / path.with_suffix(".json").name).write_text(raw)
                (args.out / path.with_suffix(".json").name).write_text(
                    json.dumps(game, separators=(",", ":"))
                )
                games.append(dict(id=path.stem, players=game["players"], deck=key))
                index = args.out / "index.json"
                index.with_suffix(".tmp").write_text(json.dumps(games))
                index.with_suffix(".tmp").replace(index)
            except Exception as error:
                raise RuntimeError(f"Failed to verify {path}") from error
        print("Verified", len(games), "matches")
    finally:
        for env in envs.values():
            env.close()


if __name__ == "__main__":
    main()
