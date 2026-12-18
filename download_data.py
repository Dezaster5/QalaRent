"""Download the original public housing workbooks from Kazakhstan's statistics office."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from html import unescape
from pathlib import Path
import csv
import re
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
ARCHIVE = "https://stat.gov.kz/ru/industries/economy/prices/spreadsheets/"
LAST_RELEASE = "2026-11"
MONTH_NAMES = (
    "январь февраль март апрель май июнь июль август сентябрь октябрь ноябрь декабрь"
).split()
LINK = re.compile(r'<a[^>]*href="([^"]*/file/ru/)"[^>]*>\s*([^<]+?)\s*</a>')


def fetch(url):
    request = Request(url)
    with urlopen(request, timeout=30) as response:
        return response.read()


def year_links(year):
    links = {}
    # The Bureau moved the series between archive categories in 2022.
    categories = (26908,) if year < 2022 else (19521, 19090, 26908) if year == 2022 else (19521,)
    for category in categories:
        page = ARCHIVE + "?" + urlencode({"name": category, "year": year})
        for href, label in LINK.findall(fetch(page).decode("utf-8")):
            title = unescape(label).lower().replace("cентябрь", "сентябрь")
            if "на рынке жилья" not in title:
                continue
            month = next((i for i, name in enumerate(MONTH_NAMES, 1) if name in title), None)
            if month is None:
                numeric = re.search(r"(?<!\d)(0?[1-9]|1[0-2])[./]\s*(20\d\d)", title)
                month = int(numeric[1]) if numeric else None
            published_year = re.search(r"20\d\d", title)
            if month and published_year and int(published_year[0]) == year:
                links.setdefault(f"{year}-{month:02}", (urljoin(ARCHIVE, href), page))
    return links


def download(item):
    period, (url, page) = item
    current = list((RAW / "monthly").glob(period + ".*"))
    if len(current) > 1:
        raise ValueError(f"More than one original workbook for {period}")
    blob = current[0].read_bytes() if current else fetch(url)
    if blob.startswith(b"PK"):
        extension = ".xlsx"
    elif blob.startswith(bytes.fromhex("D0CF11E0")):
        extension = ".xls"
    elif blob.startswith(b"Rar!"):
        extension = ".rar"
    else:
        raise ValueError(f"Expected an Excel file for {period}: {url}")
    relative = "monthly/" + period + extension
    if not current:
        (RAW / relative).write_bytes(blob)
    return period, relative, url, page, sha256(blob).hexdigest()


def main():
    (RAW / "monthly").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=6) as pool:
        years = range(2017, int(LAST_RELEASE[:4]) + 1)
        links = {period: source for year in pool.map(year_links, years)
                 for period, source in year.items() if period <= LAST_RELEASE}
        expected = {f"{year}-{month:02}" for year in years for month in range(1, 13)
                    if f"{year}-{month:02}" <= LAST_RELEASE}
        if set(links) != expected:
            raise ValueError(f"Archive months differ from the project period: {sorted(expected ^ links.keys())}")
        print(f"Found {len(links)} monthly releases.")
        results = list(pool.map(download, sorted(links.items())))
    manifest = RAW / "manifest.csv"
    if manifest.exists():
        with manifest.open(encoding="utf-8") as file:
            original = {row["month"]: row for row in csv.DictReader(file)}
        for month, _, url, _, checksum in results:
            if month in original and (original[month]["sha256"] != checksum or original[month]["source_url"] != url):
                raise ValueError(f"Source changed for {month}. Check the original release before updating.")
    pending = manifest.with_suffix(".tmp")
    with pending.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["month", "file", "source_url", "archive_url", "sha256"])
        writer.writerows(results)
    pending.replace(manifest)


if __name__ == "__main__":
    main()
