# QalaRent — presentation notes

Group IT2-2312 · Introduction to Data Science

Open [QalaRent](../../dashboard/index.html) and choose **Project**. Each person has about 2–3 minutes. Use the [report](../Final_Report.pdf) if more details are needed.

## 1. Tusupkali Miras — topic and data

**Open** Project → Data, then Back to app → Overview.

- Students and other renters need to know when to search and how much money to save.
- The dataset has 357 rows, from 119 monthly releases of the Bureau of National Statistics.
- One row is one city in one month. The main study has 252 rows from 2019 to 2025.
- The rent index measures the monthly change. An index of 98.5 means a 1.5% decrease.
- Explain how the code handles Astana / Nur-Sultan, decimal commas, missing values and duplicates.
- Large changes are marked using IQR and kept in the main study.

Show Shymkent and 45 m² on Overview. The November 2026 estimate is 203,940 ₸.

## 2. Chorshanbiev Dilshod — analysis and tests

**Open** Project → Calculations → Charts → Tests.

- Explain the calendar. October in Shymkent has 7 rises out of 7 years. The median change was about 1.67%.
- Change the period to 2017–2025. August and October both have 8 rises out of 9.
- Show the histogram and box plot. Most changes are small, with some large values.
- August and September had 16.7 percentage points more increases than the other months.
- Explain the one-sided sign-flip test (adjusted p = 0.109) and the Friedman test (adjusted p = 0.388).
- Both p-values are above 0.05, so the evidence is limited. In October 2026, Shymkent rent fell by 1.5%.

## 3. Nasimov Temur — models and demo

**Open** Project → Models, then Back to app → Move planner.

- Training used 2019–2023. Tests used 2024–2025 and then 2026.
- Ridge predicts the size of the change. MAE drops from 1.56 to 1.24 percentage points on the first test.
- Logistic regression predicts if rent will rise. It had 15 missed rises and 13 false alerts. The simple always-rise rule had a higher F1 score.
- Show two example offers with a monthly budget of 225,000 ₸ and two people. A flat at 220,000 ₸ with a one-month deposit needs 440,000 ₸ at move-in. A flat at 230,000 ₸ with no deposit needs 230,000 ₸. Save both and compare.
- The calendar helps people start their search. The planner helps them check real offers.

## Questions to prepare for

- Why can the published rent level and rent index give different results?
- How are the seasonal counts and median calculated?
- What does a p-value tell us?
- What changes if the 40 flagged rows from the main study are removed?
- Why is a time-based train/test split important?
- Why can the current month's index cause data leakage?
- Why is the logistic model less useful for real rent alerts?
- How does `build_project.py` run the analysis?

Each team member should practise their own part and be ready to explain the code and results.
