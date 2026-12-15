"""Compatibility entry point for the original tournament scripts."""

import sys
from system_one_arcade.clash.runner import (
    DECKS,
    PROTOCOL,
    STEP_MS,
    decode,
    payload,
    play,
    predict,
    ratings,
    schedule,
    snapshot,
)

__all__ = [
    "DECKS",
    "PROTOCOL",
    "STEP_MS",
    "decode",
    "payload",
    "play",
    "predict",
    "ratings",
    "schedule",
    "snapshot",
]
from system_one_arcade.cli import main

if __name__ == "__main__":
    main(["clash", *sys.argv[1:]])
