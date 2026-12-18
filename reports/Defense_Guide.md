# QalaRent · An eight-minute demo

**Tusupkali Miras · Chorshanbiev Dilshod · Nasimov Temur**  
IT2-2312 Group · Introduction to Data Science

Open [dashboard/index.html](../dashboard/index.html). Choose **Project → Data** so the title and names are visible. The top menu switches between the renter tools and the five project tabs. **Back to app** returns to the last renter screen. Keep the browser open for all three parts. Use the [report](Final_Report.pdf) and [Python entry point](../build_project.py) for questions. Practise once with a timer. The times include the clicks.

| Time | Speaker | What to show |
| --- | --- | --- |
| 0:00–2:20 | Tusupkali Miras | Project → Data → Back to app → Overview |
| 2:20–5:00 | Chorshanbiev Dilshod | Project → Calculations → Charts → Tests |
| 5:00–8:00 | Nasimov Temur | Models → Back to app → Rent calendar → Move planner |

## 1 · Tusupkali Miras

*Start on Project → Data.*

Good afternoon. We are Miras, Dilshod and Temur from IT2-2312. Imagine that two students are moving to Shymkent in October. They have two questions. Should they start looking earlier? How much money will they need when they get the keys?

Our project is called QalaRent. We studied the months when rent went up most often in Almaty, Astana and Shymkent. We also made a planner for people who have a real offer to check.

*Show Source and scope, Data quality and the two file cells.*

We used 119 monthly releases from the Bureau of National Statistics of Kazakhstan. One row means one city in one month. We have 357 rows from January 2017 to November 2026. Our main calendar uses seven full years from 2019 to 2025. We kept two earlier years for comparison and checked what happened in 2026 separately.

The rent level tells us the monthly price per square metre. The index tells us how rent changed. Here in Shymkent, in October 2026, cell B55 on sheet 1 has an index of 98.5. We subtract 100 and get a fall of 1.5%. The price is in a separate sheet.

In Python we matched the old name Nur-Sultan with Astana and read numbers with decimal commas. We checked the city and month together. Every key had one price and one index. We kept large changes because a real jump matters to a renter.

*Click Back to app and open Overview. Pick Shymkent and leave the size at 45 m².*

At the November 2026 rate, this flat comes to about 203,940 tenge per month. Dilshod will show why we also need the calendar.

## 2 · Chorshanbiev Dilshod

*Choose Project → Calculations. Select Shymkent and October. Show the row of seven years and the frequency formula.*

Each box counts how many times rent rose from the previous month. Seven out of seven means that rent rose from September to October in every year of our main study. It does not mean a seven percent rise. The median change was about 1.67%. Some years had a much larger rise.

There is an important detail. The next October, in 2026, gave the opposite result. This is the 1.5% fall that Miras showed. It is a good reason to check listings even when the past looks very clear.

*Switch to 2017–2025, then return to 2019–2025.*

With nine years, August and October share first place in Shymkent. Both have eight rises. The dates of a study can change the answer. In the main study, Almaty had four leading months. They were April, August, September and October. Astana had January and September. Each leading month in those two cities had five rises in seven years.

*Choose Charts. Point to the histogram and box plots. Then click Tests.*

Most changes were small. A few jumps were large. This is why we show the median as well as the number of rises.

We also asked if rent rose more often in August and September. The gap was 16.7 percentage points. We kept the three cities together in each year because they can face the same events. We checked all 128 ways to change the signs of the seven yearly gaps.

After a correction for two tests, the p-value was 0.109. Our limit was 0.05. We have too little evidence to say this pattern repeats reliably. The second test compared the usual size of a change in each city. Its p-value was 0.388. It also gave limited evidence. Temur will show what we can still do with this information.

## 3 · Nasimov Temur

*Click Models. Show the two tables. Open How we calculated the scores if someone asks about the formulas.*

Can we predict next month? We trained two models on 2019 to 2023. We tested them on the next two years. Then we checked them again on 33 new rows from 2026. We kept the same models for both checks.

Ridge predicts the size and direction of the change as a number. A simple rule predicts zero change. On the first test Ridge cut the average error from 1.56 to 1.24 percentage points. In 2026 the gap was smaller. The error went from 1.70 to 1.58.

Logistic regression predicts whether rent will rise. It missed 15 rises and gave 13 false alerts in the first test. Even a rule that always said “rise” had a higher F1 score. The planner uses the published city level or a price that the renter enters.

*Click Back to app → Rent calendar. Select Shymkent and October, then Plan my move. Leave 45 m² and two people. Enter 225000 as the budget, 220000 as the listing and one month as the deposit. Add to comparison.*

Here are two example offers. The first flat fits our monthly budget. The deposit means we need 440,000 tenge at the start. That is 220,000 per person.

*Enter 230000 for the second listing. Select None for the deposit. Add to comparison.*

The second flat is 10,000 more per month. It is over our monthly budget, but it needs 210,000 less on the first day. The first deposit may come back at the end of the lease. The right choice depends on the money we have now and the rent we can pay every month.

*Open the first option. Point to Print or save PDF.*

We can take this plan to a viewing. A university housing office could test whether students make fewer mistakes with it. Later, we could offer a monthly city report to housing offices. First we would need evidence that people want it.

Our advice is to check the calendar early, compare actual offers and count the first payment before signing. Thank you.

## Questions to practise

| Question | Short answer |
| --- | --- |
| Why use the Bureau? | It has one monthly series for all three cities. Every result links back to the original sheet. |
| Why can the rent level and index tell different stories? | They are separate published measures. We use the official index for change and the level for the budget. |
| What if we remove unusual changes? | Removing 40 flagged study rows brings the seasonal gap down to 13.2 points. The direction stays positive. |
| Why do the interval and test look different? | The 95% interval resamples years. The one-sided test flips signs under the null, and Holm adjusts two tests. There are only seven years. |
| What would leak the answer? | The current index gives the target directly. The model uses city, the calendar and earlier prices and changes. |
| Why use a time split? | A random split could let later months help predict earlier ones. Every validation year comes after its training years. |
| What does a p-value of 0.03 mean? | If the null and assumptions hold, a result this extreme or more has a 3% chance under that test. It says nothing directly about the chance the null is true. |
| Can you show the code? | Start with build_project.py. Open prepare in src/data.py, seasonal_table and inference in src/analysis.py, and fit_and_score in src/models.py. |
| How can someone repeat it? | Install the pinned packages. Run python build_project.py, then python verify_project.py. The seed is 42. |
| What would improve the result? | District, room count, listing counts and release dates. Test new data before sending real alerts. |
