import unittest
from itertools import permutations, product
from model import Graph, check, intersects, inside, arc, sides, add, Q
from generate import make
from metrics import hv, diversity, normalize
import exact_bb, geo_heuristic, metaheuristic


def small():
    m = make(3)
    m.update(
        deliveries=list("ABC"),
        stations=["S"],
        coordinates=dict(H=[9, 3], A=[8, 11], B=[11, 0], C=[11, 2], S=[12, 9]),
        capacity=24,
        polygons=[
            [[x, y], [x + 2, y], [x + 2, y + 2], [x, y + 2]]
            for x, y in [(2, 2), (7, 5), (3, 8)]
        ],
    )
    return m


def brute(g):
    values = set()
    count = 0
    options = [p for k in range(len(g.s) + 1) for p in permutations(g.s, k)]
    for order in permutations(g.d):
        for stops in product(options, repeat=len(g.d) + 1):
            path = [g.h]
            for group, v in zip(stops, order + (g.h,)):
                path.extend([*group, v])
            t = g.evaluate(path)
            if t:
                values.add(t)
                count += 1
    return {
        p
        for p in values
        if not any(q != p and all(x <= y for x, y in zip(q, p)) for q in values)
    }, count


class Tests(unittest.TestCase):
    def test_control(self):
        g = Graph(small())
        f, s = exact_bb.solve(g)
        self.assertEqual((set(f), 44), brute(g))
        self.assertEqual(
            [(round(d / Q, 8), round(r / Q, 8), c) for d, r, c in sorted(f)],
            [
                (26.27272414, 2.08017530, 1),
                (28.32909493, 1.85628806, 2),
                (28.85597333, 1.95100717, 1),
                (28.94392896, 1.84502195, 2),
                (30.91234411, 1.72711993, 2),
            ],
        )
        for k, v in f.items():
            check(g, v, k)

    def test_directed(self):
        for n in (2, 3, 4):
            g = Graph(make(n))
            del g.g["H"]["D1"]
            self.assertIn("H", g.g["D1"])
            self.assertEqual(set(exact_bb.solve(g)[0]), brute(g)[0])

    def test_geometry(self):
        for c, d in [((0, 4), (4, 0)), ((4, 4), (6, 2)), ((1, 1), (6, 6))]:
            self.assertTrue(intersects((0, 0), (4, 4), c, d))
        self.assertFalse(intersects((0, 0), (4, 4), (0, 1), (4, 5)))
        m = small()
        self.assertTrue(inside((3, 3), m["polygons"][0]))
        m["coordinates"]["H"] = [3, 3]
        with self.assertRaises(ValueError):
            Graph(m)
        self.assertIsNone(arc((1, 2), (5, 2), sides(m["polygons"][0]), 1))

    def test_return(self):
        m = small()
        m.update(
            coordinates=dict(H=[0, 0], A=[1, 0]),
            deliveries=["A"],
            stations=[],
            capacity=2,
        )
        g = Graph(m)
        self.assertEqual(g.evaluate("HAH")[0], 2 * Q)
        self.assertIsNone(g.evaluate("HH"))
        self.assertIsNone(g.evaluate("HAAH"))
        self.assertEqual(exact_bb.solve(g, 0)[1]["status"], "corte sin rutas")
        m["capacity"] = 1
        self.assertEqual(exact_bb.solve(Graph(m))[1]["status"], "inviable")

    def test_tampering(self):
        g = Graph(small())
        f, _ = exact_bb.solve(g)
        value, path = next(iter(f.items()))
        with self.assertRaises(ValueError):
            check(g, path, (0, 0, 0))
        with self.assertRaises(ValueError):
            check(g, path[:-1], value)

    def test_metrics(self):
        self.assertEqual(hv([]), 0)
        self.assertEqual(
            hv([(0, 0.5, 0), (0.5, 0, 0), (0.5, 0, 0), (0.8, 0.8, 0.2)], 1), 0.75
        )
        self.assertIsNone(diversity([(1, 1, 1)] * 2))
        self.assertEqual(normalize((1,), [(1, 1)]), (0,))
        f = {}
        for p in [(1, 1, 2), (1, 1, 2), (2, 2, 1), (2, 2, 3)]:
            add(f, p, [])
        self.assertEqual(len(f), 2)

    def test_solvers(self):
        g = Graph(make(10))
        for f, s in (
            exact_bb.solve(g, 5000),
            geo_heuristic.solve(g, 42),
            metaheuristic.solve(g, 42, 100),
        ):
            self.assertTrue(f)
            for k, v in f.items():
                check(g, v, k)
