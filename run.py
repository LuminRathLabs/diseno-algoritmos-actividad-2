"""Orquestación secuencial. Cada medición arranca un intérprete nuevo."""

import argparse, hashlib, json, platform, sys, subprocess, time
from pathlib import Path
from datetime import datetime
from importlib.metadata import version
import psutil
import exact_bb, geo_heuristic, metaheuristic
from model import Graph
from generate import generate_maps

METHODS = ["BB", "Geo", "SA"]


def save(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf8")
    temp.replace(path)


def worker(folder, key):
    config = json.loads((folder / "config.json").read_text(encoding="utf8"))
    name, method, rep = key.split("_")
    raw = (folder / (name + ".json")).read_bytes()
    seed = 100 * int(name[1:]) + int(rep)
    start = time.perf_counter()
    g = Graph(json.loads(raw))
    ready = time.perf_counter()
    if method == "BB":
        front, stats = exact_bb.solve(g, config["limit"])
    elif method == "Geo":
        front, stats = geo_heuristic.solve(g, seed)
    else:
        front, stats = metaheuristic.solve(g, seed, config["steps"])
    end = time.perf_counter()
    if sys.platform == "win32":
        peak = psutil.Process().memory_info().peak_wset / 2**20
    else:
        import resource

        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (
            2**20 if sys.platform == "darwin" else 1024
        )
    save(
        folder / (key + ".json"),
        dict(
            n=len(g.d),
            method=method,
            rep=int(rep),
            seed=seed if method != "BB" else None,
            sha256=hashlib.sha256(raw).hexdigest(),
            graph_s=ready - start,
            time_s=end - ready,
            peak_MiB=peak,
            stats=stats,
            front=[dict(value=v, path=p) for v, p in sorted(front.items())],
        ),
    )


def main():
    parser = argparse.ArgumentParser(description="Comparación de rutas de drones")
    parser.add_argument("--instance", type=Path, help="un mapa JSON")
    parser.add_argument(
        "--quick", action="store_true", help="una réplica con presupuestos menores"
    )
    parser.add_argument("--nodes", type=int, help="límite BB, 0 agota el árbol")
    parser.add_argument(
        "--resume", type=Path, help="continuar una carpeta de runs con su configuración"
    )
    parser.add_argument(
        "--analyze", type=Path, help="reconstruir indicadores y figuras sin medir"
    )
    parser.add_argument("--test", action="store_true", help="ejecutar las pruebas incluidas")
    args = parser.parse_args()
    if args.test:
        import unittest
        from test_routes import Tests

        suite = unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        raise SystemExit(0 if result.wasSuccessful() else 1)
    if args.analyze:
        from analyze import report

        report(args.analyze)
        return
    if args.resume:
        folder = args.resume
        config = json.loads((folder / "config.json").read_text(encoding="utf8"))
    else:
        folder = Path("runs") / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        folder.mkdir(parents=True)
        inputs = [args.instance.read_bytes()] if args.instance else generate_maps()
        maps = {}
        for raw in inputs:
            g = Graph(json.loads(raw))
            name = f"n{len(g.d)}"
            maps[name] = hashlib.sha256(raw).hexdigest()
            (folder / (name + ".json")).write_bytes(raw)
        limit = (
            args.nodes if args.nodes is not None else (5000 if args.quick else 200000)
        )
        if limit < 0:
            parser.error("Límite negativo")
        config = dict(
            maps=maps,
            reps=1 if args.quick else 5,
            limit=limit or None,
            steps=200 if args.quick else 4000,
            attempts=32,
            budget=300,
            reference=1.1,
            normalization="min-max por mapa sobre todos los frentes",
            python=platform.python_version(),
            system=platform.platform(),
            cpu=platform.processor(),
            ram_GiB=round(psutil.virtual_memory().total / 2**30, 1),
            psutil=psutil.__version__,
            matplotlib=version("matplotlib"),
        )
        save(folder / "config.json", config)
    print(folder, flush=True)
    for rep in range(1, config["reps"] + 1):
        for name in config["maps"]:
            for j in range(3):
                method = METHODS[(j + rep - 1) % 3]
                key = f"{name}_{method}_{rep}"
                if (folder / (key + ".json")).exists():
                    continue
                print(key, flush=True)
                result = subprocess.run(
                    [sys.executable, str(Path(__file__).resolve()), "worker", str(folder), key],
                    capture_output=True,
                )
                if result.returncode:
                    (folder / (key + ".err")).write_bytes(result.stderr)
                    result.check_returncode()
    from analyze import report

    report(folder)
    print(f"Resultados y figuras en {folder.resolve()}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["worker"]:
        worker(Path(sys.argv[2]), sys.argv[3])
    else:
        main()
