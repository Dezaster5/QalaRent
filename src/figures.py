"""Make the eight numbered report figures."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from matplotlib.ticker import StrMethodFormatter

from src.analysis import correlation, frequency_matrix
from src.data import CITIES, REPORTS

COLORS = {"Almaty": "#3466f6", "Astana": "#08a68b", "Shymkent": "#f29832"}
FIGURES = REPORTS / "figures"


def save(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(FIGURES / f"{name}.png", dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def build_figures(data, outcomes, results):
    sns.set_theme(style="whitegrid", context="notebook", rc={
        "font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
        "grid.color": "#e5ebf3", "axes.edgecolor": "#dce4ef", "axes.titleweight": "bold", "axes.labelcolor": "#253a4b", "axes.titlelocation": "left",
    })
    fig, ax = plt.subplots(figsize=(9.2, 3.6))
    for city, group in data.groupby("city"):
        ax.plot(group["date"], group["rent_kzt_m2"], label=city, color=COLORS[city], linewidth=2)
    ax.set(title="Rent per square metre, 2019–2025", ylabel="KZT per m²", xlabel="Year")
    ax.set_xlim(data.date.min(), data.date.max())
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax.legend(frameon=False, ncol=3, loc="upper left")
    save(fig, "01_rent_levels")

    fig, ax = plt.subplots(figsize=(9.2, 2.8))
    matrix = frequency_matrix(data)
    years = int(data["year"].nunique())
    format_counts = (matrix / 100 * years).round().astype(int).astype(str) + f"/{years}"
    sns.heatmap(matrix, annot=format_counts, fmt="", vmin=0, vmax=100,
                cmap="Blues", linewidths=0.7, ax=ax, cbar_kws={"label": "% of years"})
    ax.set(title="How often did rent rise?", xlabel="Calendar month", ylabel="")
    ax.tick_params(axis="y", rotation=0)
    save(fig, "02_rise_frequency")

    fig, ax = plt.subplots(figsize=(9.2, 3.3))
    sns.histplot(data=data, x="change_pct", binwidth=1, color="#08a68b", ax=ax)
    ax.axvline(0, linestyle="--", linewidth=1, color="#6c4b3b")
    ax.set(title="Distribution of month-to-month changes", xlabel="Monthly change (%)", ylabel="City-months")
    save(fig, "03_change_distribution")

    fig, ax = plt.subplots(figsize=(8.3, 3.1))
    sns.boxplot(data=data, y="city", x="change_pct", hue="city", order=CITIES,
                palette=COLORS, legend=False, fliersize=3, ax=ax)
    ax.axvline(0, linestyle="--", linewidth=1, color="#687884")
    ax.set(title="Monthly changes by city", xlabel="Monthly change (%)", ylabel="")
    save(fig, "04_city_spread")

    fig, ax = plt.subplots(figsize=(9.2, 3.5))
    sns.scatterplot(data=data, x="last_change", y="change_pct", hue="city",
                    palette=COLORS, alpha=0.65, ax=ax)
    sns.regplot(data=data, x="last_change", y="change_pct", scatter=False, ci=None,
                color="#334155", line_kws={"linestyle": "--"}, ax=ax)
    ax.set(title="Current rate versus last month's rate", xlabel="Last month's change (%)", ylabel="Current change (%)")
    ax.legend(frameon=False, ncol=3)
    save(fig, "05_lag_scatter")

    fig, ax = plt.subplots(figsize=(7.7, 4.1))
    sns.heatmap(correlation(data), cmap="vlag", vmin=-1, vmax=1, annot=True, fmt=".2f",
                cbar_kws={"label": "Spearman correlation"}, ax=ax)
    ax.set(title="Rank correlations across city-months")
    ax.tick_params(axis="x", rotation=15)
    ax.tick_params(axis="y", rotation=0)
    save(fig, "06_correlation")

    fig, ax = plt.subplots(figsize=(9.2, 3.25))
    for city, group in outcomes.groupby("city"):
        ax.scatter(group["prediction"], group["residual"], color=COLORS[city], label=city, alpha=0.7)
    ax.axhline(0, color="#73818c", linestyle="--")
    ax.set(title="Ridge residuals on the 2024–2025 test set", xlabel="Predicted change (%)",
           ylabel="Actual minus predicted (pp)")
    ax.legend(frameon=False, ncol=3)
    save(fig, "07_regression_residuals")

    fig, ax = plt.subplots(figsize=(5.5, 3.4))
    sns.heatmap(np.array(results["classification"]["confusion"]), annot=True, fmt="d",
                cmap="Blues", vmin=0, cbar=False, xticklabels=["No rise", "Rise"],
                yticklabels=["No rise", "Rise"], ax=ax)
    ax.set(title="Logistic model on the 2024–2025 test set", xlabel="Predicted", ylabel="Actual")
    save(fig, "08_confusion_matrix")
