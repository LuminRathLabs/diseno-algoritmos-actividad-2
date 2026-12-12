"""Grafo de visibilidad y verificador de recorridos."""

from math import dist, isfinite
from itertools import permutations

Q = 10**12


def orient(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def on(a, b, p):
    return orient(a, b, p) == 0 and all(
        min(x, y) <= z <= max(x, y) for x, y, z in zip(a, b, p)
    )


def intersects(a, b, c, d):
    return (
        orient(a, b, c) * orient(a, b, d) < 0
        and orient(c, d, a) * orient(c, d, b) < 0
        or on(a, b, c)
        or on(a, b, d)
        or on(c, d, a)
        or on(c, d, b)
    )


def sides(poly):
    return list(zip(poly, poly[1:] + poly[:1]))


def inside(p, poly):
    # Paridad de cruces del rayo horizontal, con el borde incluido.
    odd = False
    for a, b in sides(poly):
        if on(a, b, p):
            return True
        if (a[1] > p[1]) != (b[1] > p[1]) and (orient(a, b, p) > 0) == (b[1] > a[1]):
            odd = not odd
    return odd


def gap(p, a, b):
    x, y = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * x + (p[1] - a[1]) * y) / (x * x + y * y)))
    return dist(p, (a[0] + t * x, a[1] + t * y))


def arc(a, b, edges, k):
    if any(intersects(a, b, c, d) for c, d in edges):
        return None
    sep = min(
        min(gap(a, c, d), gap(b, c, d), gap(c, a, b), gap(d, a, b)) for c, d in edges
    )
    length = dist(a, b)
    return round(Q * length), round(Q / (1 + sep)), round(Q * k * length)


class Graph:
    def __init__(self, data):
        self.data = data
        try:
            self.h, self.d, self.s, self.xy, polys, cap, k = (
                data[key]
                for key in "hub deliveries stations coordinates polygons capacity energy_per_unit".split()
            )
            nodes = [self.h] + self.d + self.s
            if (
                not self.d
                or not polys
                or not all(isinstance(n, str) and n for n in nodes)
                or len(set(nodes)) != len(nodes)
                or set(nodes) != set(self.xy)
            ):
                raise ValueError("Nodos ausentes o repetidos")
            if not all(
                type(v) in (float, int) and isfinite(v) and v >= 1e-10 for v in (cap, k)
            ):
                raise ValueError("Capacidad y consumo deben ser positivos")
            for p in list(self.xy.values()) + [p for poly in polys for p in poly]:
                if len(p) != 2 or not all(type(x) == int for x in p):
                    raise ValueError("Se requieren pares de enteros")
            if len(set(map(tuple, self.xy.values()))) != len(nodes):
                raise ValueError("Coordenadas repetidas")
            for poly in polys:
                e = sides(poly)
                if (
                    len(set(map(tuple, poly))) != len(poly)
                    or len(poly) < 3
                    or any(
                        on(poly[i - 1], poly[i], poly[(i + 1) % len(poly)])
                        or on(poly[i], poly[(i + 1) % len(poly)], poly[i - 1])
                        for i in range(len(poly))
                    )
                    or any(
                        intersects(a, b, c, d)
                        for i, (a, b) in enumerate(e)
                        for j, (c, d) in enumerate(e)
                        if i + 1 < j and (i, j) != (0, len(e) - 1)
                    )
                ):
                    raise ValueError("Polígono degenerado o no simple")
                if any(inside(p, poly) for p in self.xy.values()):
                    raise ValueError("Nodo en zona prohibida")
        except (KeyError, TypeError) as err:
            raise ValueError("Esquema de instancia incorrecto") from err
        self.B = round(Q * cap)
        self.edges = [side for poly in polys for side in sides(poly)]
        self.g = {n: {} for n in nodes}
        for u, v in permutations(nodes, 2):
            w = arc(self.xy[u], self.xy[v], self.edges, k)
            if w:
                self.g[u][v] = w

    def evaluate(self, path, verify=False):
        """Con verify se recalcula la geometría sin consultar la matriz."""
        if (
            len(path) < 3
            or path[0] != self.h
            or path[-1] != self.h
            or self.h in path[1:-1]
            or sorted(x for x in path if x not in self.s and x != self.h)
            != sorted(self.d)
        ):
            return None
        D = R = C = 0
        battery = self.B
        used = set()
        for u, v in zip(path, path[1:]):
            if u == v or v in used:
                return None
            w = (
                arc(self.xy[u], self.xy[v], self.edges, self.data["energy_per_unit"])
                if verify
                else self.g[u].get(v)
            )
            if not w or w[2] > battery:
                return None
            D += w[0]
            R += w[1]
            battery -= w[2]
            if v in self.s:
                used.add(v)
                C += 1
                battery = self.B
            else:
                used.clear()
        return D, R, C


def check(graph, route, value):
    if graph.evaluate(route, True) != tuple(value):
        raise ValueError(f"Ruta o costes incorrectos: {route}")


def add(front, value, path):
    """Primer frente incremental de minimización, con un testigo por triple."""
    d, r, c = value
    if any(x <= d and y <= r and z <= c for x, y, z in front):
        return
    for old in list(front):
        if d <= old[0] and r <= old[1] and c <= old[2]:
            del front[old]
    front[value] = path
