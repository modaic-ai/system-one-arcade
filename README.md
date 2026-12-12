# Clash Royale Bench

An independent decision-model evaluation harness inspired by [Markov Studios' published protocol](https://www.markovstudios.com/research/clash-royale-bench#arena). It runs model IDs served through the Modaic API, plus two local controls, against an external [crforge](https://github.com/voonhous/crforge) installation. This repository contains evaluation code only. You supply the simulator and matching game tables.

## Preview the schedule

Python 3.10 or newer suffices for the schedule and offline tests. These commands make no network requests.

```sh
python3 bench.py mo-2.1 baselabs/mammoth-1 cloudflare/clef
python3 -m unittest -v
```

Every pair plays one game per mirror deck (Hog 2.6 and Classic Starter), swapping seats between games. Eight entrants yield 56 games. Each game gets a deterministic seed from the schedule.

## Run matches

Use Java 21 and the [crforge Python installation instructions](https://github.com/voonhous/crforge/blob/983fe2225a092d24d41e5be51a4f12d998a67ea1/python/README.md) at revision `983fe2225a092d24d41e5be51a4f12d998a67ea1`. Build the env distribution and prepare your own compatible tables. Set `CRFORGE` to the absolute checkout path and `TABLES` to the versioned directory containing the tables. From this repository:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install "$CRFORGE/python"
# On macOS, point the Python bridge at the JDK.
if [ "$(uname)" = Darwin ]; then export JAVA_HOME="$(/usr/libexec/java_home -v 21)"; fi
CRFORGE_INSTALL="$CRFORGE/env/build/install/env" python -m unittest -v
python bench.py random wait --install "$CRFORGE/env/build/install/env" --tables "$TABLES" --out runs/smoke
```

For a hosted run, set `MODAIC_API_KEY` in your environment. Use a fresh output directory per tournament. Hosted calls incur normal inference charges and a match can make hundreds of requests per player.

```sh
python bench.py mo-2.1 baselabs/mammoth-1 --seed 42 \
  --install "$CRFORGE/env/build/install/env" --tables "$TABLES" --out runs/pair
```

## Scoring and timing

Each model sees its own seat's observation. One API request asks whether to play, which slot and tile to use, and how long to sleep. The runner samples up to 48 legal placements per playable slot in action order and maximizes the product of the two choice probabilities over legal pairs. It skips inference when no play is available. The random control plays a sampled legal action every 500 ms when possible. The wait control never plays.

The simulator advances five ticks (250 ms) per step. Both seats see the same simulation instant. The runner submits a chosen action one step later if the card and placement are still valid. API wall time is measured separately. A seat submitting an action can next decide on the following step.

- `game-N.jsonl` records setup, table hash, choices, stale moves, submitted actions, request latency and token usage.
- `matches.jsonl` records completed games. Seat zero scores 1 for a win, 0.5 for a draw and 0 for a loss. Truncation or a simulator fault aborts the run.
- `leaderboard.json` reports regularized Bradley–Terry ratings centered at 1500 (L2 coefficient 0.25 in natural log odds), call counts, input tokens and median request latency.

Compare ratings within a run. The prompts, tile sampling, scheduling and rating regularization are independent implementation choices. Published Markov ratings are on a separate scale. The optional integration test runs the Java synthetic environment without game tables or API calls. Full ladder matches with hosted inference still require verification.
