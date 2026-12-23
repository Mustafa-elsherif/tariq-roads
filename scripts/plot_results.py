"""Two charts for the README: error by method, and error by hours ahead."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BLUE, ORANGE, INK, SOFT, GRID = "#257de0", "#f47230", "#1f1f1f", "#6b6b6b", "#e6e6e6"


def main() -> None:
    test = json.loads((ROOT / "docs" / "results.json").read_text(encoding="utf-8"))["test"]
    errors = test["mean_abs_error"]
    names = sorted(errors, key=errors.get, reverse=True)
    fig, (left, right) = plt.subplots(
        1, 2, figsize=(11, 4.2), dpi=150, gridspec_kw={"width_ratios": [1.15, 1]}
    )
    for ax in (left, right):
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color(GRID)
        ax.tick_params(colors=SOFT, labelsize=9)
    colors = [BLUE if n.startswith("Trees") else "#9bb7d6" for n in names]
    bars = left.barh(names, [errors[n] for n in names], color=colors, height=0.6)
    left.bar_label(
        bars, labels=[f"{errors[n]:.0f}" for n in names], padding=4, color=INK, fontsize=9
    )
    left.set_xlabel("mean error, vehicles an hour", color=SOFT, fontsize=9)
    left.set_title(
        "A day ahead, October 2017 to September 2018", loc="left", color=INK, fontsize=11
    )
    left.xaxis.grid(True, color=GRID)
    left.set_axisbelow(True)

    h = test["by_horizon"]
    right.plot(h["hours_ahead"], h["best_baseline"], color=ORANGE, lw=2)
    right.plot(h["hours_ahead"], h["trees"], color=BLUE, lw=2)
    right.text(
        24.4, h["best_baseline"][-1], "usual for the hour", color=INK, fontsize=9, va="center"
    )
    right.text(24.4, h["trees"][-1], "trees", color=INK, fontsize=9, va="center")
    right.set_xlim(1, 30)
    right.set_ylim(0, 320)
    right.set_xticks([1, 6, 12, 18, 24])
    right.set_xlabel("hours ahead", color=SOFT, fontsize=9)
    right.set_title("Error by hours ahead", loc="left", color=INK, fontsize=11)
    right.yaxis.grid(True, color=GRID)
    right.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(ROOT / "docs" / "results.png")


if __name__ == "__main__":
    main()
