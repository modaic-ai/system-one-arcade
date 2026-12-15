"""Build a bounded menu from one player's observations only."""

from dataclasses import dataclass
from functools import lru_cache
from math import hypot

LIMIT = 12
PROTOCOL = "joint-v3"
ASSISTED = "joint-v2"

# Fixed tile indices. The choice list depends only on card type and legality.
LANES = (3, 14)
SPELL_GRID = tuple((x, y) for y in (5, 11, 16, 21, 26) for x in LANES) + (
    (8, 14),
    (9, 28),
)
GROUND_GRID = tuple((x, y) for y in (3, 7, 11, 14) for x in (3, 8, 14))


def fixed_placements(name, options):
    grid = SPELL_GRID if name in ("Fireball", "Zap", "Arrows") else GROUND_GRID
    selected = {}
    for x, y in grid:
        tile = min(options, key=lambda a: ((a[1] - x) ** 2 + (a[2] - y) ** 2, a[0]))
        selected[tile] = ""
    return selected


# Supplemental descriptions for the two benchmark decks, crforge tables 17.456.261210.
# Unit facts and level-dependent spell damage come from the running simulator.
# Per-unit damage, attack interval and movement speed in the pinned level 11 ladder.
LEVEL_11 = {
    "Knight": (202, 1.2, 1),
    "MiniPekka": (755, 1.6, 1.5),
    "Musketeer": (217, 1, 1),
    "Archer": (112, 0.9, 1),
    "Giant": (253, 1.5, 0.75),
    "HogRider": (317, 1.6, 2),
    "Cannon": (202, 1, 0),
    "Skeletons": (81, 1.1, 1.5),
    "IceGolemite": (84, 2.5, 0.75),
    "IceSpirits": (110, None, 2),
}
TABLE_HASH = "68fd183ca597b6745fe238f12111055900b92717"

GUIDE = {
    "Knight": "Ground melee tank. Soak hits for ranged allies.",
    "MiniPekka": "High single-target ground damage. Stop tanks.",
    "Musketeer": "Ranged air/ground support. Protect behind a tank.",
    "Archer": "Two ranged air/ground attackers. Support or split lanes.",
    "Giant": "Slow tank. Shield supporting troops on a push.",
    "HogRider": "Fast river jumper. Pressure a tower.",
    "Cannon": "Stationary ground defense, 30s lifetime. Pull attackers toward center.",
    "Skeletons": "Three fragile melee troops. Distract single attackers.",
    "IceGolemite": "Slow tank. Kite defenders. Death slows enemies within 2 tiles.",
    "IceSpirits": "Jumps once, freezes air/ground within 1.5 tiles for 1.1s.",
    "Fireball": "Air/ground splash and knockback. Lead moving groups or hit troops and tower together.",
    "Arrows": "Three air/ground waves over 0.4s. Clear swarms.",
    "Zap": "Air/ground splash. Stun for 0.5s to interrupt attacks.",
    "Log": "Rolls toward increasing y. Knock back ground troops along a lane.",
}


@dataclass(frozen=True)
class Enemy:
    name: str
    hp: int
    x: float
    y: float
    vx: float
    vy: float
    air: bool = False

    def future(self, seconds):
        return self.x + self.vx * seconds, self.y + self.vy * seconds


@lru_cache(maxsize=1)
def card_facts(vector):
    return {
        vector.vocabulary[i]: fact
        for i, fact in (vector.unit_facts() | vector.spell_facts()).items()
        if vector.vocabulary[i] in GUIDE
    }


def reference(name, fact, scale, pinned=False):
    if hasattr(fact, "damage"):
        area = (
            f"width {2 * fact.radius / scale:g}, length {fact.roll / scale:g}"
            if fact.roll
            else f"radius {fact.radius / scale:g}"
        )
        stats = f"{area}, {fact.damage} damage ({fact.tower_damage} vs crown tower)"
    else:
        stats = f"{fact.hitpoints} HP each, range {fact.range / scale:g}"
        if pinned:
            damage, interval, speed = LEVEL_11[name]
            rate = f"every {interval:g}s" if interval else "once"
            stats += f", {damage} damage {rate}, {speed:g} tiles/s"
        if fact.buildings_only:
            stats += ", targets buildings only"
    return f"{stats}. {GUIDE[name]}"


def spell_options(name, fact, options, enemies, delay, scale):
    """Keep distinct predicted target sets and stationary alternatives for movers."""
    radius, roll = fact.radius / scale, fact.roll / scale
    speed = {"Fireball": 12, "Arrows": 22}.get(name)
    targets = [e for e in enemies if fact.hits_air or not e.air]
    modes = (True, False) if any(e.vx or e.vy for e in targets) else (True,)
    best = {}
    for action, col, row in options:
        x, y = col + 0.5, row + 0.5
        eta = delay + (hypot(x - 9, y - 3) / speed if speed else 0)
        for lead in modes:
            hits = []
            error = 0
            for i, e in enumerate(targets):
                # The Log rolls at 4 tiles/s after landing.
                seconds = eta + (max(0, e.y - y) / 4 if roll else 0)
                tx, ty = e.future(seconds if lead else 0)
                if roll and not y <= ty <= y + roll:
                    continue
                distance = abs(tx - x) if roll else hypot(tx - x, ty - y)
                if distance <= radius:
                    hits.append(i)
                    error += distance
            if not hits:
                continue
            key = (tuple(hits), lead)
            rank = (error, -row if roll else 0, action)
            if key not in best or rank < best[key][0]:
                best[key] = rank, (action, col, row), eta
    selected = {}
    for hits, lead in sorted(best, key=lambda k: (not k[1], -len(k[0]), k[0])):
        _, option, eta = best[hits, lead]
        if option in selected:
            continue
        names = ", ".join(f"{targets[i].name}({targets[i].hp}HP)" for i in hits[:4])
        if len(hits) > 4:
            names += f" +{len(hits) - 4}"
        timing = "path" if roll else f"~{eta:.1f}s"
        selected[option] = (
            f"{timing}, {'projected' if lead else 'if stationary'}: {names}"
        )
        if len(selected) == LIMIT:
            break
    return selected


def placements(name, fact, options, enemies, delay, scale):
    if hasattr(fact, "damage"):
        spells = spell_options(name, fact, options, enemies, delay, scale)
        if spells:
            return spells
    # Always retain both lanes and a central pull. Snap to legal tile centers.
    anchors = [
        (3.5, 14.5),
        (14.5, 14.5),
        (8.5, 11.5),
        (9.5, 11.5),
        (3.5, 4.5),
        (14.5, 4.5),
    ]
    for e in sorted(enemies, key=lambda e: e.y):
        if e.y < 20 and e.name not in ("KingTower", "PrincessTower"):
            anchors.extend([(e.x, e.y - 1), (e.x, e.y - 4)])
    anchors.extend([(5, 9), (13, 9), (2, 12), (16, 12), (8, 4), (10, 4)])
    selected = {}
    for x, y in anchors:
        tile = min(options, key=lambda a: (a[1] + 0.5 - x) ** 2 + (a[2] + 0.5 - y) ** 2)
        selected[tile] = ""
        if len(selected) == LIMIT:
            break
    return selected
