"""Image-only Pac-Man and Ms. Pac-Man evaluation with the browser simulator or ALE."""

import base64
import io
import json
import os
import random
from statistics import mean, median

from .. import providers, report
from .browser import BrowserGame, REVISION

ENVIRONMENTS = {"pacman": "ALE/Pacman-v5", "ms-pacman": "ALE/MsPacman-v5"}
ALE_PROTOCOL = "ale-rgb-v1"
FRAME_SKIP = 4
STICKINESS = 0.25


def configure(parser):
    parser.add_argument("--engine", choices=("browser", "ale"), default="browser")
    parser.add_argument(
        "--simulator",
        default=os.getenv("PACMAN_DIR", ".simulators/pacman"),
        help="Local masonicGIT/pacman checkout",
    )
    parser.add_argument("--variant", choices=ENVIRONMENTS, default="pacman")
    parser.add_argument("--episodes", type=int, default=3)
    parser.add_argument(
        "--max-steps", type=int, default=4500, help="Decision cap per episode"
    )


def frame_url(frame):
    if isinstance(frame, str):
        return frame
    from PIL import Image

    buf = io.BytesIO()
    Image.fromarray(frame).save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def predict(model, frame, actions):
    url = frame_url(frame)
    body = {
        "model": model,
        "state": {"screen": [{"type": "image_url", "image_url": {"url": url}}]},
        "questions": {
            "move": {
                "type": "choice",
                "instructions": "Maximize the game score. Eat pellets and fruit, avoid dangerous ghosts and chase vulnerable ghosts after a power pellet. Choose the next joystick direction from this screen.",
                "criteria": {
                    key: (
                        "Release joystick" if key == "NOOP" else f"Move {key.lower()}"
                    )
                    for key in actions
                },
            }
        },
    }
    result, latency = providers.request(body)
    move = result["answers"]["move"]["choice"]
    if move not in actions:
        raise ValueError(f"Invalid joystick choice {move!r}")
    return move, {"latency_ms": latency, "tokens": result["usage"]["input_tokens"]}


def episode(env, model, seed, limit, log, decide=predict):
    rng = random.Random(seed)
    frame, _ = env.reset(seed=seed)
    actions = env.unwrapped.get_action_meanings()
    total = 0
    outcome = "step_limit"
    for step in range(1, limit + 1):
        metrics = {}
        if model == "random":
            move = rng.choice(actions)
        elif model == "wait":
            move = "NOOP"
        else:
            move, metrics = decide(model, frame, actions)
        frame, reward, done, truncated, _ = env.step(actions.index(move))
        total += float(reward)
        log(dict(step=step, action=move, reward=float(reward), **metrics))
        if done or truncated:
            outcome = "game_over" if done else "truncated"
            break
    return dict(model=model, seed=seed, score=total, steps=step, outcome=outcome)


def run(args):
    if min(args.episodes, args.max_steps) < 1:
        raise ValueError("Episodes and max steps must be positive")
    schedule = [
        dict(model=m, seed=args.seed + i)
        for i in range(args.episodes)
        for m in args.models
    ]
    if args.engine == "browser":
        protocol = "browser-rgb-v1"
        settings = dict(environment="masonicGIT/" + args.variant, revision=REVISION)

        def make_env():
            return BrowserGame(args.simulator, args.variant, FRAME_SKIP)
    else:
        protocol = ALE_PROTOCOL
        env_id = ENVIRONMENTS[args.variant]
        settings = dict(environment=env_id, repeat_action_probability=STICKINESS)
        if args.out:
            import ale_py
            import gymnasium as gym

            gym.register_envs(ale_py)

        def make_env():
            return gym.make(
                env_id, frameskip=FRAME_SKIP, repeat_action_probability=STICKINESS
            )

    if not report.begin(
        args,
        protocol,
        schedule,
        frameskip=FRAME_SKIP,
        max_steps=args.max_steps,
        **settings,
    ):
        return
    scores = {m: [] for m in args.models}
    calls = {m: [] for m in args.models}
    with (args.out / "episodes.jsonl").open("w") as results:
        for i, setup in enumerate(schedule):
            model = setup["model"]
            with (
                make_env() as env,
                (args.out / f"episode-{i}.jsonl").open("w") as trace,
            ):

                def log(event):
                    if "tokens" in event:
                        calls[model].append(event)
                    print(json.dumps(event), file=trace)

                log(setup)
                result = episode(env, model, setup["seed"], args.max_steps, log)
                print(json.dumps(result), file=results, flush=True)
                scores[model].append(result["score"])
    report.finish(
        args.out,
        {
            m: dict(
                mean_score=mean(scores[m]),
                median_score=median(scores[m]),
                episodes=len(scores[m]),
                **report.usage(calls[m]),
            )
            for m in sorted(scores, key=lambda m: mean(scores[m]), reverse=True)
        },
    )
