# Clash Royale Bench

An independent decision-model evaluation harness inspired by [Markov Studios' published protocol](https://www.markovstudios.com/research/clash-royale-bench#arena). It runs model IDs served through the Modaic API, plus two local controls, against an external [crforge](https://github.com/voonhous/crforge) installation. This repository contains evaluation code only. You supply the simulator and matching game tables.

## Preview the schedule

Python 3.10 or newer suffices for the schedule and offline tests. These commands make no network requests.

```sh
python3 -m system_one_arcade clash mo-2.1 baselabs/bison-1 openrouter:cloudflare/clef
python3 -m unittest -v
```

Every pair plays one game per mirror deck (Hog 2.6 and Classic Starter), swapping seats between games. Eight entrants yield 56 games. Each game gets a deterministic seed from the schedule.

## Run matches

Use Java 21 and the [crforge Python installation instructions](https://github.com/voonhous/crforge/blob/983fe2225a092d24d41e5be51a4f12d998a67ea1/python/README.md) at revision `983fe2225a092d24d41e5be51a4f12d998a67ea1`. Build the env distribution and prepare your own compatible tables. Set `CRFORGE` to the absolute checkout path and `TABLES` to the versioned directory containing the tables. From the repository root, with Python 3.12:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install "$CRFORGE/python"
# On macOS, point the Python bridge at the JDK.
if [ "$(uname)" = Darwin ]; then export JAVA_HOME="$(/usr/libexec/java_home -v 21)"; fi
CRFORGE_INSTALL="$CRFORGE/env/build/install/env" python -m unittest -v
python -m system_one_arcade clash random wait --install "$CRFORGE/env/build/install/env" --tables "$TABLES" --out runs/smoke
```

For a hosted run, set `MODAIC_API_KEY` in your environment. Use a fresh output directory per tournament. Hosted calls incur normal inference charges and a match can make hundreds of requests per player.

```sh
python -m system_one_arcade clash mo-2.1 baselabs/bison-1 --seed 42 \
  --install "$CRFORGE/env/build/install/env" --tables "$TABLES" --out runs/pair
```

## Scoring and timing

The default `joint-v3` protocol gives each model only its own seat's observation. One request asks for one complete action (for example, Fireball at tile 3,25) or wait, plus a reconsideration delay. The runner maps the returned choice directly to a legal simulator action. It skips inference if no card is playable. The random control samples one offered placement every 500 ms when possible. The wait control never plays.

- Each hand card has a short usage guide. The simulator supplies HP, range, building targeting and spell damage. Supplemental stats and mechanics in `tactics.py` describe tables `17.456.261210`. Per-unit damage, attack intervals and speeds are included only for the matching level 11 table hash.
- In v3 each card gets up to 12 fixed points snapped to the nearest legal tile, with duplicates removed. Fireball, Zap and Arrows cover both lanes and two center points. Troops, buildings and The Log use a home-side grid. Enemy positions and movement never select or rank placements. The model sees current positions, HP and measured velocities, plus card facts and projectile speeds. This is a structured observation with coarse aiming, not screen input.
- Use `--protocol joint-v2` to reproduce the assisted menu below.

### Assisted targeting (v2 only)

- Up to 12 legal placements per slot are offered, for at most 49 choices including wait. Units have lane, defense and interception options. Spells consider every legal tile and retain representative targets, including clusters and tower combinations. The Log checks a forward strip. If no targets are found the menu falls back to legal lane placements.
- Spell hints are estimates. They use current centers, observed movement over the last step, the submission and simulator delays, and approximate flight time for Fireball and Arrows. A second estimate keeps targets stationary. Neither predicts future turns, knockback, deaths or new deployments. Arrows uses an approximate area across waves.
- Traces include the protocol and a readable play description. Keep these results separate from earlier independent card and position runs. The new menu supplies shared tactical assistance, so ratings measure a different task.

### Timing and logs

The simulator advances five ticks (250 ms) per step. Both seats see the same simulation instant. The runner submits a chosen action one step later if the card and placement are still valid. API wall time is measured separately. A seat submitting an action can next decide on the following step.

- `game-N.jsonl` records setup, table hash, choices, stale moves, submitted actions, request latency and token usage.
- `matches.jsonl` records completed games. Seat zero scores 1 for a win, 0.5 for a draw and 0 for a loss. Truncation or a simulator fault aborts the run.
- `leaderboard.json` reports regularized Bradley–Terry ratings centered at 1500 (L2 coefficient 0.25 in natural log odds), call counts, input tokens and median request latency.

Compare ratings within a run. The prompts, tile sampling, scheduling and rating regularization are independent implementation choices. Published Markov ratings are on a separate scale. The optional integration test runs the Java synthetic environment without game tables or API calls. See [the 182-match run](../results/clash/joint-v3/README.md) for the historical results.

## Verify saved matches

Run this from the checkout with your simulator installed. The verifier checks the table hash and replays the recorded inputs to compare final results.

```sh
python replay.py --install "$CRFORGE/env/build/install/env" --tables "$TABLES" --runs runs/smoke --out runs/verified
```

The optional [local viewer](../viewer/clash/) also needs scene files and local artwork. The verifier produces replay data independently of that artwork. The original `bench.py` and `replay.py` entry points remain available for local scripts.
