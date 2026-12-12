"""Ramificación y poda multiobjetivo con etiquetas de recursos."""

from collections import Counter
from functools import lru_cache
from model import add


def solve(g, limit=None):
    front, labels, stats = {}, {}, Counter()
    bits = {v: 1 << i for i, v in enumerate(g.d)}
    stations = {v: 1 << i for i, v in enumerate(g.s)}
    order = {u: sorted(row.items(), key=lambda a: a[1][0]) for u, row in g.g.items()}

    @lru_cache(maxsize=8192)
    def lower(u, mask):
        # Una salida por cada origen obligatorio. Se relaja el orden de visita.
        dest = [v for v in g.d if bits[v] & mask]
        targets = dest + g.s + [g.h]
        D = R = E = 0
        for source in [u] + dest:
            row = g.g[source]
            costs = [row[v] for v in targets if v in row]
            if not costs:
                return None
            D += min(x[0] for x in costs)
            R += min(x[1] for x in costs)
            E += min(x[2] for x in costs)
        return D, R, E

    def visit(path, mask, used, battery, d, r, c):
        if limit is not None and stats["nodes"] >= limit:
            return False
        stats["nodes"] += 1
        u = path[-1]
        bound = lower(u, mask)
        if bound is None:
            stats["dead"] += 1
            return True
        x, y, e = bound
        stops = c + max(0, (e - battery + g.B - 1) // g.B)
        if any(a <= d + x and b <= r + y and z <= stops for a, b, z in front):
            stats["bounds"] += 1
            return True
        bucket = labels.setdefault((u, mask, used), [])
        if any(
            a <= d and b <= r and z <= c and charge >= battery
            for a, b, z, charge in bucket
        ):
            stats["labels"] += 1
            return True
        bucket[:] = [
            (a, b, z, h)
            for a, b, z, h in bucket
            if not (d <= a and r <= b and c <= z and battery >= h)
        ]
        bucket.append((d, r, c, battery))
        for v, (dx, dy, de) in order[u]:
            if de > battery:
                stats["battery"] += 1
                continue
            if v == g.h:
                if not mask:
                    add(front, (d + dx, r + dy, c), path + [v])
                    stats["routes"] += 1
            elif v in bits:
                if mask & bits[v] and not visit(
                    path + [v], mask ^ bits[v], 0, battery - de, d + dx, r + dy, c
                ):
                    return False
            elif not used & stations[v] and not visit(
                path + [v], mask, used | stations[v], g.B, d + dx, r + dy, c + 1
            ):
                return False
        return True

    done = visit([g.h], (1 << len(g.d)) - 1, 0, g.B, 0, 0, 0)
    status = (
        ("certificado" if front else "inviable")
        if done
        else ("corte con rutas" if front else "corte sin rutas")
    )
    lower.cache_clear()
    return front, dict(stats, status=status)
