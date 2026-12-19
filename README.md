# QalaRent

**When does rent usually go up in Almaty, Astana and Shymkent?**

Introduction to Data Science (ANL6301)  
Group IT2-2312

- Tusupkali Miras
- Chorshanbiev Dilshod
- Nasimov Temur

## About the project

QalaRent studies how rent changes during the year in three cities of Kazakhstan. It also helps people estimate their rent, choose a month to move and plan their budget.

[Open the website](https://dezaster5.github.io/QalaRent/) | [Project section](https://dezaster5.github.io/QalaRent/dashboard/index.html#research) | [Report (PDF)](reports/Final_Report.pdf)

## Data

The data come from the [Bureau of National Statistics of Kazakhstan](https://stat.gov.kz/ru/industries/economy/prices/spreadsheets/). There are 357 rows from January 2017 to November 2026. Each row describes the rent in one city for one month.

The main study covers 2019–2025 (252 rows). The 2026 data provide an extra check of the results.

## Main results

| City | Months with the most rent increases | Years with an increase (2019–2025) |
| --- | --- | --- |
| Almaty | April, August, September, October | 5 out of 7 |
| Astana | January, September | 5 out of 7 |
| Shymkent | October | 7 out of 7 |

The statistical tests show limited evidence of a stable seasonal pattern. Rent fell by 1.5% in Shymkent in October 2026, so past increases do not guarantee future ones.

## How to run

Open `dashboard/index.html` in a browser or use the website. Select **Project** to see the data, calculations, graphs, tests and models.

To run the analysis, use Python 3.12 from the project folder on Windows.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe build_project.py
.\.venv\Scripts\python.exe verify_project.py
```

The data are already included. The old RAR files require `tar.exe` on Windows or `bsdtar` on Linux/macOS.

## Project structure

| File or folder | Purpose |
| --- | --- |
| `data/raw/` | Original data |
| `data/processed/` | Clean data and results |
| `src/` | Data cleaning, analysis and models |
| `dashboard/` | Website |
| `reports/` | PDF report and saved charts |
| `build_project.py` | Runs the full analysis |
| `verify_project.py` | Checks the results |

The main libraries are Pandas, NumPy, SciPy, Scikit-learn, Matplotlib, Seaborn and Plotly.

Data sources and the use of AI are described in the report. Fonts and icons use [Manrope](https://github.com/google/fonts/tree/main/ofl/manrope) and [Lucide](https://lucide.dev/license).
