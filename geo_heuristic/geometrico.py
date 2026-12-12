"""Construcción voraz aleatorizada con anticipación y retroceso limitado."""

from model import Q, add
from random import Random

WEIGHTS = [(0.75, 0.15, 0.1), (0.15, 0.75, 0.1), (0.2, 0.2, 0.6), (0.4, 0.4, 0.2)]


def solve(g, seed, attempts=32, budget=300):
    rng = Random(seed)
    front = {}
    total = success = 0
    for i in range(attempts):
        a, b, c = WEIGHTS[i % len(WEIGHTS)]
        count = 0

        def extend(path, left, used, energy):
            nonlocal count
            if count >= budget:
                return None
            count += 1
            candidates = []
            for v, (d, r, e) in g.g[path[-1]].items():
                if e > energy:
                    continue
                if v == g.h:
                    if not left:
                        return path + [v]
                    continue
                station = v in g.s
                if v in used or not station and v not in left:
                    continue
                rem = left - {v}
                seen = used | {v} if station else set()
                charge = g.B if station else energy - e
                # Debe quedar al menos un salto legal desde v.
                if not any(
                    w[2] <= charge
                    and (z in rem or z in g.s and z not in seen or z == g.h and not rem)
                    for z, w in g.g[v].items()
                ):
                    continue
                score = a * e / g.B + b * r / Q + c * station
                candidates.append(
                    (score * rng.uniform(0.65, 1.35), v, rem, seen, charge)
                )
            for _, v, rem, seen, charge in sorted(candidates):
                answer = extend(path + [v], rem, seen, charge)
                if answer:
                    return answer
            return None

        path = extend([g.h], set(g.d), set(), g.B)
        total += count
        if path:
            success += 1
            add(front, g.evaluate(path), path)
    return front, dict(
        nodes=total, routes=success, status="aproximado" if front else "sin rutas"
    )
