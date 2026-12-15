# Pac-Man and Ms. Pac-Man

The default protocol `browser-rgb-v1` drives [masonicGIT/pacman](https://github.com/masonicGIT/pacman/tree/7407174c1d6a38be8cd230577489e39e0873145b) in headless Chromium. It starts the original Pac-Man mode. Pass `--variant ms-pacman` to switch to Ms. Pac-Man.

Follow the [quick start](../README.md#quick-start). If the external checkout is elsewhere, set `PACMAN_DIR` or pass `--simulator /path/to/pacman`. The adapter checks the bundle hash and loads test hooks in memory. It leaves the on-disk simulator unchanged. Use `ARCADE_CHROMIUM` to select a local Chromium executable.

```sh
system-one-arcade pacman random wait --variant ms-pacman --episodes 5 --seed 42 --out runs/ms-controls
```

For a hosted trial, configure `MODAIC_API_KEY` in your environment. This example makes up to 100 paid calls.

```sh
system-one-arcade pacman mo-2.1 random --episodes 1 --max-steps 100 --out runs/vision-check
```

## Method

- Each entrant gets a fresh environment and the same sequence of episode seeds. The default is three episodes starting at seed 42.
- The model receives a lossless PNG of the current RGB screen and a fixed instruction. It has no RAM access, game coordinates, future frames or prior decisions. The available inputs are up, down, left, right and release. Releasing the joystick lets movement continue along the current path.
- Each input is held for up to four play ticks. Startup, death and other noninteractive states advance without decisions. A fresh browser context and a seeded random number generator isolate episodes. Inference time is recorded separately from game time.
- Each episode stops at game over, environment truncation or the decision cap (default 4,500). Rewards are changes in the simulator score. Check `episodes.jsonl` for capped runs before interpreting a score as a full game.
- `random` samples the legal actions uniformly, including NOOP. `wait` always releases the joystick. The default hosted budget is at most 13,500 requests per model.
- The trace records actions, rewards and request metrics. It excludes actual images and credentials. An invalid response fails the run.

For fine-tuning comparisons, evaluate the baseline and the specific trained revision on the same variant with held-out seeds. Keep both the per-seed results and aggregate statistics.

## Optional Atari comparison

Install `python -m pip install -e '.[ale]'` and pass `--engine ale` to select `ale-rgb-v1`. This uses `ALE/Pacman-v5` or `ALE/MsPacman-v5` with a four-frame skip, a 0.25 repeat-action probability and the environment's legal inputs. Keep these scores separate from the browser simulator. The previous teacher training experiment used Atari observations, so evaluate its checkpoint on the same environment before drawing conclusions about transfer.
