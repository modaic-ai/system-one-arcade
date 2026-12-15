# System One Arcade

How well can a decision model play a game when it has to make a new choice every few frames? System One Arcade runs seeded experiments and saves the evidence behind each score.

| Benchmark | What the model sees | Decision | Score |
| --- | --- | --- | --- |
| [Clash Royale](docs/clash.md) | Its own seat's structured board state and card facts | Card and tile together, or wait | Head-to-head Elo and W/L/D |
| [Pac-Man](docs/pacman.md) | One RGB screen | Joystick direction or release | Mean and median episode score |
| [Ms. Pac-Man](docs/pacman.md) | One RGB screen | Joystick direction or release | Mean and median episode score |

The games run in external environments. This repository contains evaluation code and results. No game binaries or artwork are bundled.

## Quick start

Use Python 3.12. Preview either schedule directly from the checkout without installing a simulator or making API calls.

```sh
python3 -m system_one_arcade clash random wait
python3 -m system_one_arcade pacman mo-2.1 random --episodes 5
```

Run a local control experiment with the external [masonicGIT simulator](https://github.com/masonicGIT/pacman). The checkout stays in an ignored directory.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[pacman]'
playwright install chromium --only-shell
git clone https://github.com/masonicGIT/pacman.git .simulators/pacman
git -C .simulators/pacman checkout 7407174c1d6a38be8cd230577489e39e0873145b
system-one-arcade pacman random wait --episodes 3 --out runs/controls
cat runs/controls/report.md
```

Adding `--out` starts execution. Choose a new directory. Hosted models incur inference costs. Use controls to check your installation before running a tournament.

| Model argument | Transport | Environment variable |
| --- | --- | --- |
| `random`, `wait` | Local controls | None |
| `mo-2.1` or a workspace/model ID | Modaic | `MODAIC_API_KEY` |
| `vercel:provider/model` | Vercel AI Gateway (Clash only) | `AI_GATEWAY_API_KEY` |
| `openrouter:provider/model` | OpenRouter (Clash only) | `OPENROUTER_API_KEY` |

## Experiments

[Clash Royale · 14 models, 182 games](results/clash/joint-v3/README.md) compares independent decisions, assisted placements and unaided joint choices. The raw match outcomes let you recompute every rating.

[Pac-Man · browser controls](results/pacman/browser-rgb-v1/report.md) records three seeds for random and idle controls. Two runs produced identical scores and action traces.

Every completed run writes a schedule and settings to `manifest.json`, per-game JSONL traces, a JSON and CSV leaderboard, and a Markdown table in `report.md`. Keep raw runs local. For a write-up, include the game version, model revisions, protocol, seeds, decision budget, latency and outcomes. Use the same seeds and settings for every entrant. Scores across different games have different units.

## Adding a benchmark

1. Create a game module with `configure(parser)` and `run(args)`. Register it in `system_one_arcade/cli.py`.
2. Define what a player observes, legal actions, clock, stopping conditions and a versioned protocol. Keep simulator imports lazy so previews work offline.
3. Use `report.begin` for the schedule, `providers.request` for hosted decisions and `report.finish` for results. Add controls and test the simulator independently of the network.
4. Add a protocol page and a small reproducible results directory when you publish the experiment.

Run `python -m unittest discover -v` for offline tests. Set `TEST_BROWSER=1` for the external browser integration. Set `TEST_ALE=1` with the optional `ale` extra for Atari integration tests. Set `CRFORGE_INSTALL` with the crforge Python bindings for the synthetic Clash test.
