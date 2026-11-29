"""Draw the report figures (SVG) from the experiment JSON; needs matplotlib (requirements-report.txt)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Callable

DEFAULT_DATA = "docs/report/data"
DEFAULT_OUT = "docs/report/figures"
INSTALL_HINT = (
    "matplotlib is needed for charts: "
    "python3 -m venv .venv && .venv/bin/pip install -r requirements-report.txt"
)

VARIANT_LABELS = {
    "minimax": "Minimax",
    "alphabeta_unordered": "Alfa-beta sem ordenação",
    "alphabeta": "Alfa-beta com ordenação",
    "deepening": "Aprofundamento iterativo + tabela",
}


def _budget_axis(ax, budgets: list[float]) -> None:
    """Log-scale time axis labelled with the budgets themselves (0,05 rather than 5×10⁻²)."""
    from matplotlib.ticker import NullLocator

    ax.set_xscale("log")
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xticks(budgets, [f"{b:g}".replace(".", ",") for b in budgets])


def _save(fig, path: Path) -> None:
    fig.tight_layout()
    fig.savefig(path, format="svg", metadata={"Date": None})


def search_cost(data: dict, out: Path) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(6.5, 4))
    for variant, label in VARIANT_LABELS.items():
        rows = [r for r in data["results"] if r["variant"] == variant]
        ax.plot([r["depth"] for r in rows], [r["avg_nodes"] for r in rows], marker="o", label=label)
    ax.set_yscale("log")
    ax.set_xlabel("Profundidade (jogadas)")
    ax.set_ylabel("Nós expandidos por busca (média)")
    ax.set_title("Custo da busca por profundidade")
    ax.legend()
    ax.grid(True, alpha=0.3)
    _save(fig, out / "search_cost.svg")


def depth_vs_time(data: dict, out: Path) -> None:
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter

    fig, (left, right) = plt.subplots(1, 2, figsize=(9, 3.8))
    for agent, ax, key, ylabel, title in (
        ("alphabeta", left, "avg_depth", "Profundidade alcançada (jogadas)", "Alfa-beta"),
        ("mcts", right, "avg_nodes", "Iterações por jogada (média)", "MCTS"),
    ):
        rows = [r for r in data["results"] if r["agent"] == agent]
        ax.plot([r["budget"] for r in rows], [r[key] for r in rows], marker="o")
        _budget_axis(ax, data["params"]["budgets"])
        ax.set_xlabel("Tempo por jogada (s)")
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        ax.grid(True, alpha=0.3)
    right.set_yscale("log")
    right.yaxis.set_major_locator(LogLocator(subs=(1, 2, 5)))
    right.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}".replace(",", ".")))
    right.yaxis.set_minor_formatter(NullFormatter())
    fig.suptitle("O que cada agente faz com o tempo disponível")
    _save(fig, out / "depth_vs_time.svg")


def depth_ladder(data: dict, out: Path) -> None:
    import matplotlib.pyplot as plt

    results = data["results"]
    players = results["players"]
    n = len(players)
    grid = [[float("nan") if v is None else v for v in row] for row in results["score"]]
    fig, ax = plt.subplots(figsize=(7, 6))
    image = ax.imshow(grid, cmap="RdYlGn", vmin=0, vmax=1)
    for i in range(n):
        for j in range(n):
            if i != j:
                dark = grid[i][j] < 0.15 or grid[i][j] > 0.85
                ax.text(j, i, f"{grid[i][j]:.2f}", ha="center", va="center", fontsize=8,
                        color="white" if dark else "black")
    ax.set_xticks(range(n), players, rotation=45, ha="right")
    ax.set_yticks(range(n), players)
    ax.set_xlabel("Adversário")
    ax.set_ylabel("Jogador (pontuação dele)")
    ax.set_title("Pontuação no confronto (vitória = 1, empate = 0,5)")
    fig.colorbar(image, ax=ax, label="Pontuação")
    _save(fig, out / "depth_ladder.svg")


def time_ladder(data: dict, out: Path) -> None:
    import matplotlib.pyplot as plt

    rows = data["results"]
    fig, ax = plt.subplots(figsize=(6.5, 4))
    ax.errorbar(
        [r["budget"] for r in rows], [r["alphabeta_score"] for r in rows],
        yerr=[r["stderr"] for r in rows], marker="o", capsize=4, label="Alfa-beta (± 1 erro padrão)",
    )
    ax.axhline(0.5, linestyle="--", color="gray", label="Igualdade (0,5)")
    _budget_axis(ax, data["params"]["budgets"])
    ax.set_ylim(0, 1.05)
    ax.set_xlabel("Tempo por jogada (s)")
    ax.set_ylabel("Pontuação do alfa-beta contra o MCTS")
    ax.set_title("Alfa-beta contra MCTS com o mesmo tempo")
    ax.legend()
    ax.grid(True, alpha=0.3)
    _save(fig, out / "time_ladder.svg")


CHARTS: dict[str, Callable[[dict, Path], None]] = {
    "search_cost": search_cost,
    "depth_vs_time": depth_vs_time,
    "depth_ladder": depth_ladder,
    "time_ladder": time_ladder,
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Draw the report figures from the experiment JSON.")
    parser.add_argument("--data", default=DEFAULT_DATA, help=f"JSON directory (default {DEFAULT_DATA})")
    parser.add_argument("--out", default=DEFAULT_OUT, help=f"SVG directory (default {DEFAULT_OUT})")
    args = parser.parse_args(argv)
    try:
        import matplotlib
    except ImportError:
        print(INSTALL_HINT, file=sys.stderr)
        return 1
    matplotlib.use("Agg")
    matplotlib.rcParams["svg.hashsalt"] = "connect-four"
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    drawn = 0
    for name, draw in CHARTS.items():
        path = Path(args.data) / f"{name}.json"
        if not path.exists():
            print(f"missing {path}, skipped")
            continue
        draw(json.loads(path.read_text()), out)
        print(out / f"{name}.svg")
        drawn += 1
    return 0 if drawn else 1


if __name__ == "__main__":
    sys.exit(main())
