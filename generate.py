"""Mapas anidados sobre una misma ciudad sintética."""

from random import Random
from pathlib import Path
import json
from model import inside


def make(n):
    rng = Random(2212)
    polygons = [
        [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]
        for x, y, w, h in [(21, 26, 13, 16), (62, 54, 13, 17), (39, 73, 11, 11)]
    ]
    xy = {"H": [50, 50], "S": [25, 60], "T": [76, 37]}
    deliveries = [f"D{i+1}" for i in range(n)]
    for name in deliveries:
        while True:
            p = [rng.randint(5, 95), rng.randint(5, 95)]
            if p not in xy.values() and not any(inside(p, poly) for poly in polygons):
                break
        xy[name] = p
    return dict(
        hub="H",
        stations=["S", "T"],
        deliveries=deliveries,
        coordinates=xy,
        polygons=polygons,
        capacity=190,
        energy_per_unit=1,
        seed=2212,
        unit="100 m",
    )


def generate_maps():
    """Devuelve las cuatro instancias de la memoria en formato JSON."""
    for n in (10, 15, 20, 25):
        yield json.dumps(make(n), indent=2).replace("\n", "\r\n").encode("utf8")


if __name__ == "__main__":
    folder = Path("data")
    folder.mkdir(exist_ok=True)
    for raw in generate_maps():
        n = len(json.loads(raw)["deliveries"])
        (folder / f"n{n}.json").write_bytes(raw)
