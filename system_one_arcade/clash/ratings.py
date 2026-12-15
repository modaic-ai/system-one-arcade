import math
from collections import Counter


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
