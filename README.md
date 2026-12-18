# QalaRent

**When does rent usually go up in Almaty, Astana and Shymkent?**

Introduction to Data Science · ANL6301 · IT2-2312 Group  
Tusupkali Miras · Chorshanbiev Dilshod · Nasimov Temur

## Start here

[Open QalaRent online](https://dezaster5.github.io/QalaRent/) · [Open the class presentation](https://dezaster5.github.io/QalaRent/dashboard/index.html#research)

Extract the whole ZIP. Open [dashboard/index.html](dashboard/index.html) in a browser. The charts, source files, planner and report work offline. There is no server to start. Keep the folders together.

## For renters

| Tab | What you can do |
| --- | --- |
| **Overview** | Choose a city card and set the flat size. The three prices and the chart show the monthly cost for the same floor area. Use the date menu to see past prices. |
| **Rent calendar** | Choose a city and a month. See how often rent went up and when to start checking offers. |
| **Move planner** | Check a listing, enter a deposit and split the rent. Compare up to four offers and print one plan. |

## For the class presentation

Choose **Project** in the top right of the app or [open the project directly](dashboard/index.html#research). The menu changes to five tabs. **Back to app** returns to the last rent screen. The project filters have their own state, so trying a calculation does not change a saved plan.

| Project tab | Evidence |
| --- | --- |
| [Data](dashboard/index.html#research) | Research question, team, original files, cleaning, cell addresses and CSV |
| [Calculations](dashboard/index.html#calculations) | Full city calendar, study periods, counts, median and a worked example for a selected year |
| [Charts](dashboard/index.html#charts) | Six charts with conclusions and a table of descriptive statistics |
| [Tests](dashboard/index.html#tests) | Two hypotheses, the seasonal gap, confidence interval and adjusted p-values |
| [Models](dashboard/index.html#models) | Model comparison, score calculations, time split, leakage and prediction files |

Use [the report](reports/Final_Report.pdf) for the methods and [the three-speaker guide](reports/Defense_Guide.md) for practice.

## A two-minute demo

1. On **Overview**, leave November 2026 selected. Choose Shymkent and 45 m². The city estimate is 4,532 × 45 = **203,940 ₸**.
2. In **Rent calendar**, select October for Shymkent. Rent rose in all seven Octobers from 2019 to 2025. In October 2026 it fell by 1.5%. Click **Plan my move**.
3. Try a monthly budget of 225,000 ₸, two people and one month of deposit. Enter an example listing at 220,000 ₸. Click **Add to comparison**. Rent fits the budget, but the two people need 440,000 ₸ at move-in.
4. Change the listing to 230,000 ₸ and the deposit to **None**. Add it. This option costs 10,000 ₸ more per month but needs 210,000 ₸ less at the start. The deposit on the first flat may be returned.
5. Click **Open** on an option, then **Print or save PDF** for a one-page plan. Saved options stay in this tab until you reload it. The example prices are for practice.

The move month selects a historical comparison. The estimate uses the rate for the month selected on Overview. Change that month to try an older rate. Rent varies by district, size, condition and contract. Allow extra money for utilities and moving.

## Main findings

| City | Months with the most rises in 2019–2025 | Years with a rise |
| --- | --- | --- |
| Almaty | April, August, September, October | 5 of 7 each |
| Astana | January, September | 5 of 7 each |
| Shymkent | October | 7 of 7 |

The share of rises was 16.7 percentage points higher in August and September than in other months. After the Holm correction, p was 0.109. Seven years give limited evidence of a common seasonal effect. In the longer 2017–2025 period, August and October shared first place in Shymkent with 8 of 9 years each.

Ridge reduced mean absolute error from 1.56 to 1.24 percentage points in 2024–2025 and from 1.70 to 1.58 in January–November 2026. The logistic model had a ROC AUC of 0.54 and 0.47 in those periods. Its alerts were too weak to guide a move. The planner uses published levels or the user's own offer.

## Rebuild with Python

Use Python 3.12. The build uses the 119 original releases in this folder. Windows includes `tar.exe` for the older RAR files. On macOS or Linux, install `bsdtar` from libarchive. Installation of the Python packages needs internet access. The build itself runs offline.

Open PowerShell in the project folder on Windows.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe build_project.py
.\.venv\Scripts\python.exe verify_project.py
```

On macOS or Linux, run these commands in the project folder.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python build_project.py
.venv/bin/python verify_project.py
```

A new process runs the full study with seed 42. It checks the SHA-256 hashes, extracts the tables and writes the processed data, eight charts, report and dashboard. Close the PDF before rebuilding. Save a separate copy if you have edited the submission date on page 1.

## Data and method

The [Bureau of National Statistics of Kazakhstan](https://stat.gov.kz/ru/industries/economy/prices/spreadsheets/) publishes monthly housing tables. We credit the Bureau under its [data use terms](https://stat.gov.kz/en/description/). The package covers January 2017 to November 2026. [The manifest](data/raw/manifest.csv) gives the link and checksum for each file. The optional `download_data.py` script checks the archive and fetches missing releases. The supplied files are enough for the study.

- **357 rows** each describe one city in one month. The published rent level measures asking rent in tenge per m². The official monthly index measures the change. An index of 100 means no change. A value above 100 counts as a rise. The ratio of two published prices can differ from the index.
- We standardise Astana and Nur-Sultan, read decimal commas and keep the original sheet and cell references. An outer join checks for exactly one price and one index per city and month. There are no missing targets or duplicate keys. Empty lag fields at the start of a series mean earlier records are unavailable.
- **252 rows** cover seven complete study years from 2019 to 2025. The two earlier years supply past values and a longer comparison. The 2017–2025 quartiles set the limits for unusual changes. We keep all 40 flagged study observations and show what happens without them.
- We fit models using 2019–2023, select settings with earlier years in each training fold and test on 2024–2025. The models stay fixed for the 33 additional observations in 2026. The calendar uses complete years only.

## Project map

| Path | Purpose |
| --- | --- |
| `build_project.py` | Run all stages in order |
| `verify_project.py` | Check the saved releases, headline results and dashboard against the data |
| `src/data.py` | Extract, join, clean and create features |
| `src/analysis.py` | Count rises, find ties, calculate statistics, run two tests and bootstrap |
| `src/models.py` | Fit Ridge, logistic regression and simple rules using time splits |
| `src/figures.py` | Save eight Matplotlib and seaborn figures in `reports/figures/` |
| `src/story.py` and `src/report.py` | Shared titles and the ReportLab PDF |
| `src/dashboard.py` and `src/layout.html` | Prepare the Plotly dashboard and its data |
| `dashboard/charts.js` and `dashboard/style.css` | Rent tools, navigation, local comparisons and print layout |
| `dashboard/study.js` | Interactive calculations, statistical tests and model scores for the presentation |
| `data/raw/monthly/` | Unchanged official releases |
| `data/processed/rent_monthly.csv` | All 357 records and original cell references |
| `data/processed/rent_2019_2025.csv` | The 252 study records |
| `data/processed/seasonal_calendar.csv` | Counts and medians for each city and calendar month |
| `data/processed/results.json` | Data checks, tests, sensitivity results and scores |
| `data/processed/test_predictions.csv` and `update_predictions.csv` | One prediction per test row for the two periods |

## Next step for the product

A university housing office could try QalaRent with students. Give two groups the same pair of offers. Measure the time and the number of mistakes when they calculate the first payment, with and without QalaRent. If it helps, the office could test a paid monthly city report while students keep the free calculator. The pilot would need real users and feedback before a commercial launch.

The dashboard uses [Manrope](https://github.com/google/fonts/tree/main/ofl/manrope), [Lucide](https://lucide.dev/license) and [Plotly.js](https://github.com/plotly/plotly.js). The font and icon licences are in `dashboard/assets/`.
