"""Run a seeded decision benchmark. Omit --out to preview without inference."""

import argparse
from pathlib import Path

from . import providers
from .clash import runner as clash
from .pacman import runner as pacman


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    games = parser.add_subparsers(dest="game", required=True)
    for name, module in (("clash", clash), ("pacman", pacman)):
        sub = games.add_parser(name, help=module.__doc__)
        sub.add_argument("models", nargs="+", help="Model IDs, random or wait")
        sub.add_argument("--seed", type=int, default=42)
        sub.add_argument("--out", type=Path, help="New directory. Enables execution.")
        module.configure(sub)
        sub.set_defaults(run=module.run)
    args = parser.parse_args(argv)
    if len(set(args.models)) != len(args.models):
        parser.error("Model IDs must be distinct")
    if args.seed < 0:
        parser.error("Seed must be nonnegative")
    try:
        for model in args.models:
            providers.validate(model, args.game, bool(args.out))
        args.run(args)
    except (ValueError, FileExistsError, ModuleNotFoundError) as exc:
        parser.error(str(exc))
