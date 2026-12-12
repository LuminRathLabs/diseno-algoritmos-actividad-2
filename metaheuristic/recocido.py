"""Recocido con archivo externo y cuatro preferencias."""

from math import exp
from random import Random
from model import Q, add
from geo_heuristic import solve as construct, WEIGHTS


def neighbor(path, g, rng):
    p = path.copy()
    i, j = rng.sample(range(1, len(p) - 1), 2) if len(p) > 3 else (1, 1)
    move = rng.randrange(5)
    if move == 0:
        p[i], p[j] = p[j], p[i]
    elif move == 1:
        p.insert(j, p.pop(i))
    elif move == 2:
        i, j = sorted((i, j))
        p[i : j + 1] = reversed(p[i : j + 1])
    elif move == 3 and g.s:
        p.insert(rng.randrange(1, len(p)), rng.choice(g.s))
    else:
        stops = [i for i, v in enumerate(p) if v in g.s]
        if stops:
            p.pop(rng.choice(stops))
    return p


def solve(g, seed, steps=4000):
    front, stats = construct(g, seed)
    if not front:
        return front, stats
    rng = Random(seed + 100000)
    accepted = valid = 0
    n = len(g.d) + 1
    for a, b, c in WEIGHTS:

        def score(t):
            return (
                a * t[0] * g.data["energy_per_unit"] / g.B + b * t[1] / Q + c * t[2]
            ) / n

        current = min(front, key=score)
        path = front[current]
        for i in range(steps):
            candidate = neighbor(path, g, rng)
            value = g.evaluate(candidate)
            if value is None:
                continue
            valid += 1
            add(front, value, candidate)
            delta = score(value) - score(current)
            T = 0.025 * (0.0001 / 0.025) ** (i / steps)
            if delta <= 0 or rng.random() < exp(-delta / T):
                path, current = candidate, value
                accepted += 1
    return front, dict(stats, valid=valid, accepted=accepted)
