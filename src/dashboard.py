"""Prepare the data and English interface for the offline rental planner."""

import json
from string import Template

from plotly.offline import get_plotlyjs

from src.analysis import correlation, seasonal_table
from src.data import ROOT, END
from src.story import GROUP, SOURCE, TEAM, TITLE


def build_dashboard(data, core, profile, tests, models):
    directory = ROOT / "dashboard"
    (directory / "plotly.min.js").write_text(get_plotlyjs(), encoding="utf-8")

    # Calculate all three calendars here, using full calendar years only.
    windows = {"2019–2025": core, "2017–2025": data[data.year <= END], "2023–2025": core[core.year >= 2023]}
    calendars = {}
    for label, frame in windows.items():
        rows = seasonal_table(frame)
        calendars[label] = rows.to_dict(orient="records")

    fields = ["city", "month", "rent_kzt_m2", "change_pct", "price_cell", "index_cell", "file", "rent_index"]
    monthly = data[fields].rename(columns={"rent_kzt_m2": "rent", "change_pct": "change"})
    payload = {
        "monthly": monthly.to_dict(orient="records"),
        "calendars": calendars,
        "tests": tests, "models": models,
    }
    template = Template((ROOT / "src" / "layout.html").read_text(encoding="utf-8"))
    corr = correlation(core)
    html = template.substitute(
        payload=json.dumps(payload, separators=(",", ":"), allow_nan=False),
        team=" · ".join(TEAM), group=GROUP, question=TITLE, source=SOURCE,
        releases=len(data) // 3, total=len(data), study=len(core), flagged=profile["flagged"],
        duplicates=profile["rows"] - profile["keys"], missing=profile["missing_raw_targets"],
        renamed=profile["legacy_names"], lag=f"{corr.loc['Monthly change', 'Last change']:.2f}",
        level=f"{corr.loc['Rent level', 'Monthly change']:.2f}",
        zeros=int(core["change_pct"].eq(0).sum()),
    )
    (directory / "index.html").write_text(html, encoding="utf-8")
