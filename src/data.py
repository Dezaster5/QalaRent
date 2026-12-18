"""Read and check the city's rent level and monthly index in each official release."""

from calendar import month_abbr, month_name
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import shutil
import subprocess

import numpy as np
import pandas as pd

from download_data import LAST_RELEASE

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
CITIES = ["Almaty", "Astana", "Shymkent"]
START, END = 2019, 2025
SEED = 42
MONTHS = [month_abbr[i] for i in range(1, 13)]
CITY_NAMES = {
    "алматы": "Almaty", "астана": "Astana", "нур-султан": "Astana",
    "нұр-сұлтан": "Astana", "шымкент": "Shymkent",
}
RENT_LABEL = "за благоустроенное жиль"
RUSSIAN_MONTHS = (
    "январь февраль март апрель май июнь июль август сентябрь октябрь ноябрь декабрь"
).split()
PREVIOUS_MONTHS = (
    "январю февралю марту апрелю маю июню июлю августу сентябрю октябрю ноябрю декабрю"
).split()


def city_name(raw_name):
    label = str(raw_name).strip().lower().replace("–", "-").replace("‑", "-")
    for part in label.split("/"):
        key = re.sub(r"^г\.?\s*", "", part.strip())
        if key in CITY_NAMES:
            return CITY_NAMES[key]
    return None


def extract_workbook(path):
    year, month = map(int, path.stem.split("-"))
    current = rf"\b{RUSSIAN_MONTHS[month - 1]}\s+{year}(?!\d)"
    earlier = rf"\b{PREVIOUS_MONTHS[month - 2]}\s+{year - int(month == 1)}(?!\d)"
    if path.suffix == ".rar":
        # bsdtar streams the one workbook and leaves the original archive untouched.
        try:
            tar = shutil.which("bsdtar") or "tar"
            source = BytesIO(subprocess.check_output([tar, "-xOf", str(path), "*.xls"]))
        except (FileNotFoundError, subprocess.CalledProcessError) as error:
            raise RuntimeError("Reading the old RAR releases requires bsdtar (tar.exe on Windows).") from error
    else:
        source = path

    index_candidates, price_candidates = [], []
    with pd.ExcelFile(source) as workbook:
        for sheet in workbook.sheet_names:
            if not re.fullmatch(r"\d+(?:\.\d+)?", sheet.strip()):
                continue
            grid = workbook.parse(sheet, header=None, dtype=object)
            title = " ".join(grid.iloc[:3].fillna("").astype(str).to_numpy().flatten()).lower()
            is_price = "цен" in title and "индекс" not in title and ("кв." in title or "тенге" in title)
            date_headers = grid.iloc[:4].fillna("").astype(str).agg(" ".join).str.lower()
            has_month_index = re.search(earlier, date_headers.get(1, ""))
            price_columns = [i for i in (1, 2) if re.search(current, date_headers.get(i, ""))]
            for row in range(min(90, len(grid))):
                for column, value in grid.iloc[row].items():
                    if not isinstance(value, str) or RENT_LABEL not in value.lower():
                        continue
                    # Only rent-category headings can introduce a city block.
                    if column == 0 and row >= 2 and has_month_index:
                        entries = city_block(grid, row, 1, sheet)
                        if len(entries) == 3:
                            index_candidates.append(entries)
                    elif column == 0 and row >= 2 and len(price_columns) == 1:
                        entries = city_block(grid, row, price_columns[0], sheet)
                        if len(entries) == 3:
                            price_candidates.append(entries)
                    elif is_price and column >= 1 and row <= 4:
                        entries = city_block(grid, row, column, sheet)
                        if len(entries) == 3:
                            price_candidates.append(entries)
    if len(index_candidates) != 1 or len(price_candidates) != 1:
        raise ValueError(f"{path.name}: found {len(index_candidates)} index blocks and "
                         f"{len(price_candidates)} price blocks")
    return index_candidates[0], price_candidates[0]


def city_block(grid, header, column, sheet):
    entries = {}
    for row in range(header + 1, min(header + 27, len(grid))):
        label = grid.iat[row, 0]
        if any(text in str(label).lower() for text in ("аренд", "перепродажа", "продажа нового")):
            break
        city = city_name(label)
        if city is not None:
            if city in entries:
                return {}
            entries[city] = (label, grid.iat[row, column], f"{sheet}!{chr(65 + column)}{row + 1}")
        if len(entries) == 3:
            break
    return entries


def read_releases():
    manifest = pd.read_csv(RAW / "manifest.csv", dtype=str)
    indices, prices = [], []
    for item in manifest.itertuples(index=False):
        path = RAW / item.file
        if sha256(path.read_bytes()).hexdigest() != item.sha256:
            raise ValueError(f"Checksum differs for {path.name}")
        index_block, price_block = extract_workbook(path)
        for city in CITIES:
            index_name, index, index_cell = index_block[city]
            price_name, price, price_cell = price_block[city]
            indices.append([item.month, city, index_name, index, index_cell, item.file])
            prices.append([item.month, city, price_name, price, price_cell])
    keys = ["month", "city"]
    index_data = pd.DataFrame(indices, columns=keys + ["index_name", "index_raw", "index_cell", "file"])
    price_data = pd.DataFrame(prices, columns=keys + ["price_name", "price_raw", "price_cell"])
    return index_data.merge(price_data, on=keys, how="outer", validate="one_to_one", indicator=True)


def parse_number(series):
    return pd.to_numeric(
        series.astype("string").str.strip()
        .str.replace(r"[¹²³⁴⁵⁶⁷⁸⁹⁾]+$", "", regex=True)
        .str.replace(r"\s+", "", regex=True).str.replace(",", ".", regex=False),
        errors="coerce",
    ).astype(float)


def prepare(raw):
    keys = ["city", "date"]
    clean = raw.assign(
        date=pd.to_datetime(raw["month"], format="%Y-%m", errors="coerce"),
        rent_kzt_m2=parse_number(raw["price_raw"]),
        rent_index=parse_number(raw["index_raw"]),
    )
    clean.loc[~clean["rent_kzt_m2"].between(1, 100_000), "rent_kzt_m2"] = float("nan")
    clean.loc[~clean["rent_index"].between(1, 200), "rent_index"] = float("nan")
    required = keys + ["rent_kzt_m2", "rent_index"]
    invalid = clean[required].isna().any(axis=1) | clean["_merge"].ne("both")
    if invalid.any():
        raise ValueError(f"Review missing/invalid source cells before analysis:\n{clean.loc[invalid]}")
    if clean.duplicated(keys).any():
        raise ValueError("City and date must form a unique key.")
    clean = clean.sort_values(["date", "city"]).reset_index(drop=True)
    dates = pd.date_range("2017-01-01", LAST_RELEASE, freq="MS")
    expected = pd.MultiIndex.from_product([dates, CITIES], names=["date", "city"])
    actual = pd.MultiIndex.from_frame(clean[["date", "city"]])
    if not actual.equals(expected):
        raise ValueError(f"Expected three cities every month through {LAST_RELEASE}.")
    clean["year"] = clean["date"].dt.year
    clean["month_number"] = clean["date"].dt.month
    clean["month_name"] = clean["month_number"].map(dict(enumerate(month_name[1:], 1)))
    clean["season"] = clean["month_number"].map({
        12: "Winter", 1: "Winter", 2: "Winter", 3: "Spring", 4: "Spring", 5: "Spring",
        6: "Summer", 7: "Summer", 8: "Summer", 9: "Autumn", 10: "Autumn", 11: "Autumn",
    })
    clean["change_pct"] = (clean["rent_index"] - 100).round(6)
    clean["rose"] = clean["change_pct"].gt(0).astype(int)
    clean["abs_change_pct"] = clean["change_pct"].abs()
    clean["aug_sep"] = clean["month_number"].isin([8, 9])
    clean["rent_band"] = pd.cut(
        clean["rent_kzt_m2"], [0, 2500, 4000, float("inf")],
        labels=["Up to 2,500", "2,501 to 4,000", "Over 4,000"], include_lowest=True,
    )
    grouped = clean.groupby("city", sort=False)
    # Use the original study window for the descriptive flags, even after adding the update.
    history = clean.loc[clean.year <= END]
    quartiles = history.groupby("city")["change_pct"].quantile([0.25, 0.75]).unstack()
    quartiles["iqr"] = quartiles[0.75] - quartiles[0.25]
    lower = clean["city"].map(quartiles[0.25] - 1.5 * quartiles["iqr"])
    upper = clean["city"].map(quartiles[0.75] + 1.5 * quartiles["iqr"])
    clean["iqr_flag"] = ~clean["change_pct"].between(lower, upper)
    clean["last_change"] = grouped["change_pct"].shift(1)
    clean["last_rent"] = grouped["rent_kzt_m2"].shift(1)
    clean["last_three_change"] = grouped["last_change"].transform(lambda values: values.rolling(3).mean())
    clean["yoy_pct"] = grouped["rent_kzt_m2"].pct_change(12).mul(100)
    month_angle = 2 * np.pi * (clean["month_number"] - 1) / 12
    clean["month_sin"] = np.sin(month_angle)
    clean["month_cos"] = np.cos(month_angle)
    profile = {
        "rows": len(clean), "columns": len(raw.columns), "keys": int(len(actual.unique())),
        "missing_raw_targets": int(raw[["price_raw", "index_raw"]].isna().sum().sum()),
        "flagged": int(clean["iqr_flag"].sum()), "removed": 0,
        "study_rows": len(history), "update_rows": len(clean) - len(history),
        "legacy_names": int(raw["index_name"].astype(str).str.lower().str.contains("султан|сұлтан").sum()),
        "comma_indices": int(raw["index_raw"].astype(str).str.contains(",").sum()),
        "raw_types": raw.dtypes.astype(str).to_dict(),
    }
    return clean.drop(columns=["_merge"]), profile


def primary(clean):
    return clean[clean["year"].between(START, END)].copy()
