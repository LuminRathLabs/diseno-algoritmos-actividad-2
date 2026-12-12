"""Figuras reproducibles a partir de resultados ya verificados."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from model import Q

styles = {"BB": ("#334e75", "o"), "Geo": ("#ae4b12", "s"), "SA": ("#007666", "^")}


def plot(folder, summary, fronts):
    plt.rcParams.update(
        {"font.size": 12, "axes.spines.top": False, "axes.spines.right": False}
    )
    for key, label in [
        ("seconds", "Tiempo medio (s) · escala logarítmica"),
        ("hv", "Hipervolumen medio"),
        ("div", "Diversidad media"),
    ]:
        fig, ax = plt.subplots(figsize=(6.3, 2.65), layout="constrained")
        for method, (color, mark) in styles.items():
            group = [s for s in summary if s["method"] == method and s[key] != None]
            if group:
                ax.errorbar(
                    [s["n"] for s in group],
                    [s[key] for s in group],
                    yerr=[s[key + "_sd"] or 0 for s in group],
                    color=color,
                    marker=mark,
                    label=method,
                    capsize=3,
                )
        if key == "seconds":
            ax.set_yscale("log")
        else:
            ax.set_ylim(bottom=0)
        ax.set_xticks(list(fronts))
        ax.set_xlabel("Destinos")
        ax.set_title(label, loc="left", fontsize=13)
        ax.grid(axis="y", alpha=0.25)
        if ax.lines:
            ax.legend(loc="center left", bbox_to_anchor=(1, 0.5), frameon=False)
        fig.savefig(folder / (key + ".png"), dpi=220)
        plt.close(fig)
    from matplotlib.lines import Line2D

    charges = sorted(
        {v[2] for group in fronts.values() for f in group.values() for v in f}
    )
    colors = dict(
        zip(
            charges,
            ["#274773", "#cd5207", "#007660", "#813884", "#3b3b3b"]
            * max(1, len(charges)),
        )
    )
    fig, axes = plt.subplots(
        (len(fronts) + 1) // 2,
        2,
        squeeze=False,
        figsize=(6.4, 5.1),
        layout="constrained",
    )
    for ax, (n, group) in zip(axes.flat, fronts.items()):
        for m, f in group.items():
            for d, r, c in f:
                ax.scatter(
                    d / Q,
                    r / Q,
                    marker=styles[m][1],
                    s={"BB": 105, "Geo": 65, "SA": 32}[m],
                    facecolor="none" if m != "SA" else colors[c],
                    edgecolor=colors[c],
                    linewidth=1.5,
                )
        ax.set_title(f"N = {n}", fontsize=12)
        ax.grid(alpha=0.2)
        ax.tick_params(labelsize=11.6)
    for ax in list(axes.flat)[len(fronts) :]:
        ax.axis("off")
    fig.supxlabel("Distancia (unidades de 100 m)", fontsize=12)
    fig.supylabel("Riesgo acumulado", fontsize=12)
    fig.savefig(folder / "pareto.png", dpi=220)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(6.4, 0.74))
    ax.axis("off")
    handles = [
        Line2D([], [], marker=k, color="black", linestyle="", label=m)
        for m, (_, k) in styles.items()
    ] + [Line2D([], [], color=v, lw=5, label=str(c)) for c, v in colors.items()]
    ax.legend(
        handles=handles,
        ncol=4,
        loc="center",
        frameon=False,
        columnspacing=1.3,
        handlelength=1.2,
    )
    fig.savefig(folder / "legend.png", dpi=220)
    plt.close(fig)
