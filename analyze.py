"""Validación de los registros y resumen por método y tamaño."""

import csv, json, hashlib
from statistics import mean, stdev
from model import Graph, check, add, Q
from metrics import normalize, hv, diversity


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def table(path, rows):
    with path.open("w", newline="", encoding="utf8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def report(folder):
    config = read(folder / "config.json")
    summary = []
    records = []
    bounds = {}
    fronts = {}
    for name, digest in config["maps"].items():
        file = folder / (name + ".json")
        if hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            raise ValueError(name)
        g = Graph(read(file))
        n = len(g.d)
        runs = {}
        for method in ("BB", "Geo", "SA"):
            for rep in range(1, config["reps"] + 1):
                key = f"{name}_{method}_{rep}"
                row = read(folder / (key + ".json"))
                if (row["n"], row["method"], row["rep"], row["sha256"]) != (
                    n,
                    method,
                    rep,
                    digest,
                ):
                    raise ValueError(key)
                f = {}
                for item in row["front"]:
                    check(g, item["path"], item["value"])
                    add(f, tuple(item["value"]), item["path"])
                if len(f) != len(row["front"]):
                    raise ValueError("Frente incorrecto " + key)
                runs[method, rep] = (row, f)
        pool = [v for _, f in runs.values() for v in f]
        bounds[name] = [(min(col), max(col)) for col in zip(*pool)]
        fronts[n] = {}
        for (method, rep), (row, f) in runs.items():
            pts = [normalize(v, bounds[name]) for v in f]
            for v, path in f.items():
                add(fronts[n].setdefault(method, {}), v, path)
            records.append(
                dict(
                    n=n,
                    method=method,
                    rep=rep,
                    status=row["stats"]["status"],
                    seconds=row["time_s"],
                    graph=row["graph_s"],
                    MiB=row["peak_MiB"],
                    size=len(f),
                    hv=hv(pts),
                    div=diversity(pts),
                )
            )
            if rep == config["reps"]:
                group = records[-rep:]
                s = dict(
                    n=n,
                    method=method,
                    count=rep,
                    success=sum(r["size"] > 0 for r in group),
                    peak=max(r["MiB"] for r in group),
                )
                for field in ("seconds", "graph", "MiB", "size", "hv", "div"):
                    vals = [r[field] for r in group if r[field] is not None]
                    s[field] = mean(vals) if vals else None
                    s[field + "_sd"] = stdev(vals) if len(vals) > 1 else None
                    if field == "div":
                        s["pairs_runs"] = len(vals)
                summary.append(s)
    table(folder / "summary.csv", summary)
    table(folder / "replicas.csv", records)
    (folder / "bounds.json").write_text(json.dumps(bounds, indent=2), encoding="utf8")
    from plots import plot

    plot(folder, summary, fronts)
