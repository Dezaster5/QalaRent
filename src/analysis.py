"""Descriptive tables and two tests that use whole years as blocks."""

from itertools import product

import numpy as np
import pandas as pd
from scipy import stats

from src.data import CITIES, MONTHS, SEED

CORRELATION_FIELDS = {
    "rent_kzt_m2": "Rent level", "change_pct": "Monthly change",
    "last_change": "Last change", "yoy_pct": "Yearly price change",
}


def seasonal_table(data):
    result = data.groupby(["city", "month_number", "month_name"]).agg(
        rises=("rose", "sum"), years=("rose", "size"),
        median_change=("change_pct", "median"),
    ).reset_index()
    result["rise_pct"] = 100 * result["rises"] / result["years"]
    return result.sort_values(["city", "month_number"])


def frequency_matrix(data):
    return 100 * data.pivot_table(
        index="city", columns="month_number", values="rose", aggfunc="mean",
    ).reindex(index=CITIES, columns=range(1, 13)).set_axis(MONTHS, axis=1)


def describe(data):
    columns = ["rent_kzt_m2", "change_pct"]
    return data.groupby("city")[columns].describe().stack(level=0, future_stack=True)


def correlation(data):
    return data[list(CORRELATION_FIELDS)].rename(columns=CORRELATION_FIELDS).corr(method="spearman")


def peak_months(seasonal):
    maximum = seasonal.groupby("city")["rise_pct"].transform("max")
    return seasonal.loc[seasonal["rise_pct"].eq(maximum)]


def seasonal_gap(data):
    rates = data.groupby(["year", "city", "aug_sep"])["rose"].mean().unstack()
    return (100 * (rates[True] - rates[False])).groupby("year").mean()


def inference(data):
    rng = np.random.default_rng(SEED)
    gap = seasonal_gap(data)
    signs = np.array(list(product([-1, 1], repeat=len(gap))))
    effect = gap.mean()
    null = (signs * gap.to_numpy()).mean(axis=1)
    p_season = np.mean(null >= effect - 1e-10)
    resampled = rng.choice(gap.to_numpy(), size=(10_000, len(gap)), replace=True).mean(axis=1)
    lower, upper = np.quantile(resampled, [0.025, 0.975])
    rates = data.groupby(["city", "aug_sep"])["rose"].mean().mul(100).unstack()

    annual_medians = data.pivot_table(
        index="year", columns="city", values="abs_change_pct", aggfunc="median",
    )[CITIES]
    q = stats.friedmanchisquare(*(annual_medians[city] for city in CITIES)).statistic
    ranks = stats.rankdata(annual_medians.to_numpy(), axis=1)
    observed = np.square(ranks.sum(axis=0)).sum()
    repeats = 30_000
    # Each shuffle moves city labels within the same year, keeping shared years together.
    order = rng.random((repeats, len(annual_medians), len(CITIES))).argsort(axis=2)
    shuffled = np.take_along_axis(np.broadcast_to(ranks, order.shape), order, axis=2)
    null_scores = np.square(shuffled.sum(axis=1)).sum(axis=1)
    p_city = (1 + np.count_nonzero(null_scores >= observed)) / (repeats + 1)

    p_values = np.array([p_season, p_city])
    order = p_values.argsort()
    adjusted = np.empty_like(p_values)
    adjusted[order] = np.minimum(1, np.maximum.accumulate(p_values[order] * [2, 1]))
    return {
        "season": {
            "gap_pp": float(effect), "p": float(p_season), "p_holm": float(adjusted[0]),
            "ci": [float(lower), float(upper)],
            "by_year": {str(year): float(value) for year, value in gap.items()},
            "by_city": {city: [float(rates.loc[city, True]), float(rates.loc[city, False])] for city in CITIES},
        },
        "cities": {
            "q": float(q), "p": float(p_city), "p_holm": float(adjusted[1]),
            "kendall_w": float(q / (len(annual_medians) * (len(CITIES) - 1))),
            "median_by_city": annual_medians.median().to_dict(),
        },
    }
