"""
English versions of the two charts used in README.md.
Reads the existing results in output/ and does not touch the Chinese charts used in the slides.

  python plots_en.py
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import config
from plots import COLORS

plt.rcParams["font.sans-serif"] = ["DejaVu Sans"]

MODEL_EN = {
    "基準：凍結在週五收盤價": "Baseline: frozen at Friday close",
    "基準：直接用代幣漲跌": "Baseline: token move as-is",
    "線性回歸": "Linear regression",
    "隨機森林": "Random forest",
}


def source_tag():
    src = (config.DATA_DIR / "SOURCE.txt").read_text(encoding="utf-8").split()[0]
    return " (simulated data)" if src == "SIMULATED" else ""


def fig_scatter(df):
    fig, ax = plt.subplots(figsize=(7, 6))
    for i, (t, g) in enumerate(df.groupby("ticker")):
        ax.scatter(g["token_ret"] * 100, g["stock_gap"] * 100, s=40, alpha=0.75, color=COLORS[i], label=t)
    lim = max(df["token_ret"].abs().max(), df["stock_gap"].abs().max()) * 100 * 1.1
    xs = np.array([-lim, lim])
    slope, b = np.polyfit(df["token_ret"], df["stock_gap"], 1)
    ax.plot(xs, xs, "--", color="gray", lw=1, label="Fully reflected (45° line)")
    ax.plot(xs, slope * xs + b * 100, color="black", lw=1.5, label=f"Regression line (slope {slope:.2f})")
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.axhline(0, color="#ddd", lw=0.8)
    ax.axvline(0, color="#ddd", lw=0.8)
    ax.set_xlabel("Weekend token move (%)")
    ax.set_ylabel("Monday opening gap (%)")
    ax.set_title(f"Do weekend token prices reflect the Monday gap?{source_tag()}")
    ax.legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(config.OUTPUT_DIR / "fig1_scatter_en.png")
    plt.close(fig)


def fig_model_mae(res):
    fig, ax = plt.subplots(figsize=(7, 4))
    bars = ax.barh(res["模型"].map(MODEL_EN), res["MAE(%)"], color=["#9ca3af", "#9ca3af", COLORS[0], COLORS[1]])
    for bar, v in zip(bars, res["MAE(%)"]):
        ax.text(bar.get_width(), bar.get_y() + bar.get_height() / 2, f" {v:.2f}%", va="center", fontsize=9)
    ax.invert_yaxis()
    ax.set_xlabel("Mean absolute error, MAE (%), lower is better")
    ax.set_title(f"Predicting the Monday gap: error by method (test set){source_tag()}", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(config.OUTPUT_DIR / "fig2_model_mae_en.png")
    plt.close(fig)


if __name__ == "__main__":
    fig_scatter(pd.read_csv(config.OUTPUT_DIR / "weekend_table.csv"))
    fig_model_mae(pd.read_csv(config.OUTPUT_DIR / "model_results.csv"))
    print(f"Charts written to {config.OUTPUT_DIR}")
