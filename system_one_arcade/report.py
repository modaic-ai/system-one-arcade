"""Shared, credential-free run artifacts."""

import csv
import json
from pathlib import Path
from statistics import median


def begin(args, protocol, schedule, **settings):
    out = args.out
    manifest = dict(
        game=args.game,
        protocol=protocol,
        seed=args.seed,
        models=args.models,
        settings=settings,
        schedule=schedule,
    )
    if out is None:
        print(json.dumps(manifest, indent=2))
        return False
    out.mkdir(parents=True, exist_ok=False)
    write_json(out / "manifest.json", manifest)
    return True


def write_json(path: Path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def usage(calls):
    return {
        "requests": len(calls),
        "input_tokens": sum(c["tokens"] for c in calls),
        "p50_ms": median(c["latency_ms"] for c in calls) if calls else None,
        "refusals": sum(bool(c.get("refused")) for c in calls),
    }


def finish(out, rows):
    write_json(out / "leaderboard.json", rows)
    with (out / "leaderboard.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["model", *next(iter(rows.values()))])
        writer.writeheader()
        for model, values in rows.items():
            writer.writerow({"model": model, **values})
    manifest = json.loads((out / "manifest.json").read_text())
    (out / "report.md").write_text(markdown(manifest, rows), encoding="utf-8")
    print(json.dumps(rows, indent=2))


def markdown(manifest, rows):
    """Portable table for a post, with the scoring context next to the numbers."""
    settings = manifest["settings"]
    game = settings.get("environment", "Clash Royale")
    lines = [
        f"## {game} · {manifest['protocol']}",
        "",
        f"{len(rows)} entrants · {len(manifest['schedule'])} games · starting seed {manifest['seed']}",
        "",
    ]
    if "frameskip" in settings:
        lines.extend(
            [
                f"One RGB frame per decision, {settings['frameskip']} frames per action, capped at {settings['max_steps']} decisions per episode.",
                "",
            ]
        )
    columns = list(next(iter(rows.values())))
    labels = {"p50_ms": "p50 (ms)", "elo": "Elo"}
    lines.append(
        "| Model | "
        + " | ".join(labels.get(k, k.replace("_", " ").capitalize()) for k in columns)
        + " |"
    )
    lines.append("| --- |" + " ---: |" * len(columns))
    for model, row in rows.items():
        cells = ["—" if row[k] is None else str(round(row[k], 2)) for k in columns]
        lines.append(
            "| " + model.replace("|", r"\|") + " | " + " | ".join(cells) + " |"
        )
    lines.extend(
        [
            "",
            "Latency is measured per inference request. The game clock pauses during inference.",
            "",
        ]
    )
    return "\n".join(lines)
