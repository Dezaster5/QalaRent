"""Reproduce the processed data, analysis, charts, report and dashboard."""

import json
import random

import numpy as np

from src.analysis import correlation, describe, inference, peak_months, seasonal_gap, seasonal_table
from src.dashboard import build_dashboard
from src.data import END, PROCESSED, SEED, prepare, primary, read_releases
from src.figures import build_figures
from src.models import fit_and_score
from src.report import build_report


def main():
    random.seed(SEED)
    np.random.seed(SEED)
    PROCESSED.mkdir(parents=True, exist_ok=True)

    raw = read_releases()
    clean, profile = prepare(raw)
    core = primary(clean)
    monthly = seasonal_table(core)
    peaks = peak_months(monthly)
    tests = inference(core)
    history = clean[clean["year"] <= END]
    update = clean[clean["year"] > END]
    model, outcomes, later = fit_and_score(core, update)

    clean.to_csv(PROCESSED / "rent_monthly.csv", index=False)
    core.to_csv(PROCESSED / "rent_2019_2025.csv", index=False)
    monthly.to_csv(PROCESSED / "seasonal_calendar.csv", index=False)
    describe(core).to_csv(PROCESSED / "descriptive_statistics.csv")
    correlation(core).to_csv(PROCESSED / "spearman_correlations.csv")
    outcomes.to_csv(PROCESSED / "test_predictions.csv", index=False)
    later.to_csv(PROCESSED / "update_predictions.csv", index=False)
    sensitivity = {
        "main_rows": len(core),
        "full_period_gap_pp": float(seasonal_gap(history).mean()),
        "without_flagged_gap_pp": float(seasonal_gap(core.loc[~core["iqr_flag"]]).mean()),
        "main_period_flags": int(core["iqr_flag"].sum()),
        "main_period_peaks": peaks.to_dict(orient="records"),
        "full_period_peaks": peak_months(seasonal_table(history)).to_dict(orient="records"),
    }
    results = {"profile": profile, "sensitivity": sensitivity, "tests": tests, "models": model}
    (PROCESSED / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    build_figures(core, outcomes, model)
    build_report(clean, core, peaks, profile, tests, model, outcomes)
    build_dashboard(clean, core, profile, tests, model)
    print(f"Build complete. {len(clean)} clean rows, {len(core)} main rows, "
          f"{len(outcomes)} test predictions and {len(later)} update predictions.")
    print("Open reports/Final_Report.pdf or dashboard/index.html.")


if __name__ == "__main__":
    main()
