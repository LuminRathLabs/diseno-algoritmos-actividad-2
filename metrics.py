"""Indicadores sobre triples normalizados en una escala común por mapa."""

from itertools import combinations
from math import dist
from statistics import mean


def normalize(value, bounds):
    return tuple((x - a) / (b - a) if a != b else 0 for x, (a, b) in zip(value, bounds))


def hv(points, ref=1.1):
    """Barrido por franjas de x. En cada franja, unión de rectángulos yz."""
    active = []
    volume = 0
    last = 0
    area = 0
    for x, y, z in sorted(set(points)):
        volume += (x - last) * area
        active.append((y, z))
        floor = ref
        area = 0
        for u, v in sorted(active):
            if v < floor:
                area += (ref - u) * (floor - v)
                floor = v
        last = x
    return volume + (ref - last) * area


def diversity(points):
    unique = set(points)
    if len(unique) > 1:
        return mean(dist(a, b) for a, b in combinations(unique, 2))
