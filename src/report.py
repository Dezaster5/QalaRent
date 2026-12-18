"""Build the report PDF from the same results as the dashboard."""

from xml.sax.saxutils import escape

import matplotlib
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Flowable, Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from src.analysis import correlation, describe, peak_months, seasonal_gap, seasonal_table
from src.data import CITIES, END, REPORTS, ROOT
from src.story import DATE, GROUP, METHODS, SOURCE, SUBTITLE, TEAM, TITLE, month_summary

INK = colors.HexColor("#162644")
MUTED = colors.HexColor("#506380")
BLUE = colors.HexColor("#2759dc")
PALE = colors.HexColor("#eef4ff")
LINE = colors.HexColor("#dfe6f2")


class SubmissionDate(Flowable):
    """The PDF reader can change the date without a new build."""
    def __init__(self):
        super().__init__()
        self.width, self.height = 400, 29

    def draw(self):
        self.canv.setFont("DejaVu", 10)
        self.canv.setFillColor(MUTED)
        self.canv.drawString(0, 10, "Submission date")
        self.canv.acroForm.textfieldRelative(
            name="submission_date", tooltip="Submission date", value=DATE,
            x=103, y=4, width=146, height=20, fontName="Helvetica", fontSize=11,
            borderWidth=0, fillColor=PALE, textColor=INK, forceBorder=False,
        )


class Report:
    def __init__(self):
        fonts = matplotlib.get_data_path() + "/fonts/ttf/"
        pdfmetrics.registerFont(TTFont("DejaVu", fonts + "DejaVuSans.ttf"))
        pdfmetrics.registerFont(TTFont("DejaVuBold", fonts + "DejaVuSans-Bold.ttf"))
        pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVuBold")
        self.body = ParagraphStyle("Body", fontName="DejaVu", fontSize=11, leading=16,
                                   textColor=INK, spaceAfter=10)
        self.small = ParagraphStyle("Caption", parent=self.body, fontSize=9, leading=13,
                                    textColor=MUTED, spaceAfter=7)
        self.heading = ParagraphStyle("Heading", parent=self.body, fontName="DejaVuBold",
                                      fontSize=24, leading=30, spaceAfter=19, keepWithNext=True)
        self.label = ParagraphStyle("Label", parent=self.small, fontName="DejaVuBold", textColor=BLUE,
                                    spaceBefore=4, spaceAfter=7, keepWithNext=True)
        self.section = ParagraphStyle("Subheading", parent=self.body, fontName="DejaVuBold", fontSize=13,
                                      leading=17, spaceBefore=7, spaceAfter=7, keepWithNext=True)
        self.cover = ParagraphStyle("Cover", parent=self.heading, fontSize=41, leading=48)
        self.flow = []
        self.width = A4[0] - 4.4 * cm - 12

    def p(self, text, style=None):
        self.flow.append(Paragraph(text, style or self.body))

    def sub(self, text):
        self.p(text, self.section)

    def page(self, section, title):
        if self.flow:
            self.flow.append(PageBreak())
        self.p(section, self.label)
        self.p(title, self.heading)

    def table(self, title, columns, rows, widths, source):
        table_style = ParagraphStyle("Table", parent=self.body, fontSize=9.1, leading=12, spaceAfter=0)
        cell_rows = [[Paragraph("<b>" + escape(str(col)) + "</b>", table_style) for col in columns]]
        cell_rows.extend([[Paragraph(escape(str(cell)), table_style) for cell in row] for row in rows])
        table = Table(cell_rows, colWidths=[self.width * share for share in widths], repeatRows=1, hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), PALE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LINEBELOW", (0, 0), (-1, 0), 0.85, BLUE), ("LINEBELOW", (0, 1), (-1, -1), 0.35, LINE),
            ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        self.flow.append(KeepTogether([
            Paragraph(title, self.label), table, Spacer(1, 6),
            Paragraph(f"Code · {source}", self.small), Spacer(1, 6),
        ]))

    def figure(self, name, caption, comment, height=185):
        picture = Image(str(REPORTS / "figures" / f"{name}.png"))
        ratio = min(self.width / picture.imageWidth, height / picture.imageHeight)
        picture.drawWidth, picture.drawHeight = picture.imageWidth * ratio, picture.imageHeight * ratio
        self.flow.append(KeepTogether([
            picture, Paragraph(caption, self.label),
            Paragraph("Code · src/figures.py, build_figures", self.small),
            Paragraph(comment, self.body),
        ]))

    def link(self, text, url):
        self.p(f'<link href="{url}" color="#2759dc"><u>{text}</u></link>')

    def write(self):
        def footer(canvas, doc):
            canvas.bookmarkPage(f"part{doc.page}")
            canvas.setStrokeColor(LINE)
            canvas.line(2.2 * cm, 1.75 * cm, A4[0] - 2.2 * cm, 1.75 * cm)
            canvas.setFillColor(MUTED)
            canvas.setFont("DejaVu", 8.5)
            canvas.drawString(2.2 * cm, 1.25 * cm, "INTRODUCTION TO DATA SCIENCE   /   QALARENT")
            canvas.drawRightString(A4[0] - 2.2 * cm, 1.25 * cm, f"{doc.page:02d}")

        doc = SimpleDocTemplate(str(REPORTS / "Final_Report.pdf"), pagesize=A4,
                                topMargin=2.2 * cm, bottomMargin=2.2 * cm,
                                leftMargin=2.2 * cm, rightMargin=2.2 * cm,
                                title=TITLE, author=", ".join(TEAM))
        doc.build(self.flow, onFirstPage=footer, onLaterPages=footer)


def cover_and_contents(r, core, peaks, model, tests):
    r.p("QALARENT     /     INTRODUCTION TO DATA SCIENCE     /     ANL6301", r.label)
    r.flow.append(Spacer(1, 18))
    r.p(TITLE, r.cover)
    r.p(SUBTITLE, r.section)
    r.p("2019–2025 study   ·   New data through November 2026", r.small)
    width = r.width / 3
    pictures = [Image(str(ROOT / "dashboard" / "assets" / (city + ".webp")),
                      width=width, height=width * 2 / 3) for city in CITIES]
    art = Table([pictures, CITIES], colWidths=[width]*3, hAlign="LEFT")
    art.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("FONTNAME", (0, 1), (-1, 1), "DejaVuBold"),
        ("TEXTCOLOR", (0, 1), (-1, 1), MUTED), ("FONTSIZE", (0, 1), (-1, 1), 9),
    ]))
    r.flow.extend([Spacer(1, 12), art, Spacer(1, 32)])
    r.p(GROUP, r.label)
    for name in TEAM:
        r.p(name)
    r.flow.extend([Spacer(1, 10), SubmissionDate(), Spacer(1, 12)])
    r.link("Data · Bureau of National Statistics of Kazakhstan, monthly housing prices", SOURCE)

    _, lead = month_summary(peaks, "Shymkent")
    test = tests["season"]
    r.page("SUMMARY", "Abstract")
    r.p("This project asks when rent usually rises in Almaty, Astana and Shymkent. The results are for "
        "people who are planning a move and want to know when to check rental listings. The main analysis uses "
        f"{len(core)} city-month rows from 2019 to 2025. The Bureau of National Statistics of Kazakhstan provides "
        "the asking rent per square metre and a monthly rent index. We also kept two earlier years to check how "
        "the answer changes over time. We used 33 more rows from 2026 for a separate test.")
    r.p("The Python analysis checks dates, city names, missing values, repeated keys and unusual changes. "
        "It compares the share of rent rises and the median change for each calendar month. "
        "It uses two tests that compare results within years. Two models are tested on later months to see "
        "how well they predict the size and direction of the next change.")
    r.p(f"October had a rise in {lead} years in Shymkent. Almaty and Astana had more than one month at the top. "
        f"The overall August and September gap was {test['gap_pp']:+.1f} percentage points, with adjusted p = "
        f"{test['p_holm']:.3f}. The Ridge model had a mean absolute error of {model['regression']['mae']:.2f} points. "
        "The rise classifier had weak ability to rank months by risk. Use the calendar to plan when to "
        "start looking, and compare fresh listings before choosing a home.")
    r.p("Keywords · rent, monthly change, seasonality, Kazakhstan, time-based validation", r.small)

    r.page("NAVIGATION", "Contents")
    r.flow.append(Spacer(1, 8))
    contents = [
        ("1. Research question", 4), ("2. Data and import", 5), ("3. Cleaning and quality", 6),
        ("4. Transformation and features", 7), ("5. Exploratory analysis and charts", 8),
        ("6. Statistical tests and uncertainty", 12), ("7. Regression and classification", 14),
        ("8. Results, limits and reproducibility", 17), ("Sources", 19),
        ("Appendix · coverage and full scores", 20), ("Detailed rent tables", 21),
        ("The 2026 check and the move planner", 22), ("Submission checklist", 23),
    ]
    page_number = ParagraphStyle("Page", parent=r.body, alignment=TA_RIGHT)
    rows = [[Paragraph(f'<link href="#part{page}">{title}</link>', r.body),
             Paragraph(f'<link href="#part{page}">{page}</link>', page_number)] for title, page in contents]
    listing = Table(rows, colWidths=[r.width - 55, 55], hAlign="LEFT")
    listing.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE)]))
    r.flow.append(listing)


def data_chapters(r, clean, core, profile):
    r.page("CHAPTER 1", "Research question")
    r.p("Moving to a new home takes time. A renter may need time to compare flats, arrange a visit and save "
        "for a deposit. If the city usually sees rent rise in certain months, it can help to begin the search "
        "earlier. The project is for renters, students and staff who help people find housing.")
    r.sub("Main question")
    r.p("In which calendar months did rent rise most often in Almaty, Astana and Shymkent from 2019 to 2025?")
    r.sub("Three smaller questions")
    r.p("1. How many years had a rise in each month, and how large was the median change?<br/>"
        "2. Was a rise more common in August and September, and did typical change size vary by city?<br/>"
        "3. Could data already known at the end of a month help predict the next published change?")
    r.sub("What counts as useful")
    r.p("A reader should be able to pick a city, see the highest rise frequency and compare it with other "
        "months. The same person should be able to see how large a change usually was. For the prediction "
        "task, the models are useful only if their test scores improve on a simple rule and their errors are "
        "small enough to support a real choice.")
    r.p("One city in one month is the unit of analysis. A rise means the official index is above 100. "
        "The two model targets are the monthly percentage change and the yes-or-no rise flag. The scope is "
        "the city rental market for housing with basic facilities. The source has no flat-level records for "
        "this study.")

    r.page("CHAPTER 2", "Data and import")
    r.p(f"The Bureau of National Statistics of Kazakhstan publishes national housing price files each month. "
        f"The archive contains {len(clean) // 3} releases as of {DATE}. Under the Bureau's terms, official data "
        "can be reused with credit to the source. Links and download checksums are in data/raw/manifest.csv.")
    r.p("One row is one city in one month. The full panel runs from January 2017 to November 2026. "
        f"The {len(core)} main rows cover seven full calendar years. December 2018 is kept in the data for "
        "lagged values, and the two earlier years help check the main finding.")
    r.table("Table 1. Main source fields after extraction", ["Field", "Type", "Meaning and units"], [
        ("month", "Text", "Release month in YYYY-MM format."),
        ("city", "Text", "Standard English city name."),
        ("index_name, price_name", "Text", "Original spelling in each table."),
        ("price_raw", profile["raw_types"]["price_raw"], "Average asking rent, KZT per square metre."),
        ("index_raw", profile["raw_types"]["index_raw"], "Official index. The previous month equals 100."),
        ("file, price_cell, index_cell", "Text", "Original file and cell locations."),
    ], [.31, .16, .53], "src/data.py, read_releases")
    r.p(f"Pandas reads .xls and .xlsx workbooks. For older .rar releases, bsdtar reads the workbook from "
        f"the original archive. The joined import has {profile['rows']} rows and {profile['columns']} fields, "
        "including the join status. Its unique key is month plus city. The files contain several housing "
        "categories and reference periods, so the import checks the rent heading and the previous-month column.")

    r.page("CHAPTER 3", "Cleaning and quality")
    r.p("The extraction gives the columns English names and keeps the original text and cell addresses. "
        "It maps Astana and the Nur-Sultan spellings to one city key before joining the rent level and index. "
        "Then it converts the month to a date on the first day and parses the two numeric fields.")
    r.p("The join checks for one rent level and one index per key. An extra key, a missing value or an invalid "
        "number stops the build for review. Filling in a missing index could create a false rise or false zero. "
        "No target values needed a fill or a deleted row.")
    r.table("Table 2. Checks before and after cleaning", ["Check", "Joined import", "Clean data"], [
        ("Rows", profile["rows"], len(clean)),
        ("Unique city-month keys", profile["keys"], profile["keys"]),
        ("Missing rent levels or indices", f"{profile['missing_raw_targets']} (0%)", "0 (0%)"),
        ("Repeated city-month keys", "0", "0"),
        ("Types of date and targets", "Month text, mixed sources", "Date, numeric level and index"),
    ], [.43, .29, .28], "src/data.py, prepare")
    r.table("Table 3. Examples from the original releases", ["Input", "Action"], [
        ("2019-07, index source uses Nur-Sultan", "Use Astana as the project city key."),
        ("2019-07, rent sheet lists June and July", "Select the July price from column C."),
        ("2025-12, Almaty index 103,3", "Read 103.3, which means a 3.3% rise."),
        ("2022, a large rise in the monthly index", "Flag it if outside the city IQR limits. Keep it in the main study."),
    ], [.49, .51], "src/data.py, extract_workbook and parse_number")
    r.p(f"The IQR is the distance between the lower and upper quartiles. We flagged {profile['flagged']} "
        f"rows more than 1.5 IQR beyond each city’s 2017–2025 quartiles. Large changes can be part of the market "
        "story. We show a check without these rows in Chapter 6.")

    r.page("CHAPTER 4", "Transformation and features")
    r.p("The official monthly index is the base for the main outcome. The code subtracts 100 to get percentage "
        "change. It assigns 1 to positive values and 0 to flat or negative values. A month at exactly 100 stays "
        "flat at the reported precision.")
    r.table("Table 4. Derived fields and uses", ["Field", "Meaning", "Use"], [
        ("month_number, season", "Number 1–12 and calendar season", "Filters and groups"),
        ("change_pct, rose", "Official index minus 100, and rise flag", "Targets"),
        ("abs_change_pct", "Size of change in either direction", "City comparison"),
        ("rent_band", "Up to 2,500, over 2,500 to 4,000, or over 4,000 KZT/m²", "Descriptive groups"),
        ("last_rent, last_change", "Rent level and change one month earlier", "Model features"),
        ("last_three_change", "Average change over the previous three months", "Model feature"),
        ("month_sin, month_cos", "Two numbers that keep December close to January", "Model features"),
        ("yoy_pct", "Percent change in the price level over 12 months", "Correlation check"),
    ], [.29, .51, .20], "src/data.py, prepare")
    r.p("An outer join matches price and index on month and city. A one-to-one check stops repeated keys. Pandas groupby builds totals "
        "and medians. A pivot table puts the cities in rows and calendar months in columns for Figure 2. "
        "The tables give each city-month one vote. Where group sizes differ, a raw count alone can mislead.")
    r.p("Cities have no natural order. We use a yes-or-no column for each city. Using the average rise "
        "rate from all years as a city code would let future results enter the model. The pipeline scales the "
        "numeric inputs inside each training fold. All date and target operations use whole columns. "
        "Each lag is shifted within its own city after sorting by date.")


def exploration(r, core, peaks):
    r.page("CHAPTER 5  /  1 OF 4", "Exploratory analysis and charts")
    latest = core.sort_values("date").groupby("city")["rent_kzt_m2"].last()
    finish = ", ".join(f"{city} {latest[city]:,.0f} KZT" for city in CITIES)
    r.figure("01_rent_levels", "Figure 1. Published rent per square metre",
             f"By December 2025 the level per square metre was {finish}. All three "
             "series end above their 2019 levels. A line chart shows both the long rise and short drops.", 180)
    r.figure("02_rise_frequency", "Figure 2. Rise frequency by calendar month",
             "Each cell counts years with an index above 100. Darker cells mark more frequent increases. "
             "Ties are kept, so the calendar gives a group of months where the data show equal frequency.", 155)
    summaries = []
    for city in CITIES:
        months, count = month_summary(peaks, city)
        summaries.append(f"<b>{city}</b> · {months} ({count}).")
    r.p("<br/>".join(summaries))

    r.page("CHAPTER 5  /  2 OF 4", "Shape and spread")
    zeros = core["change_pct"].eq(0).sum()
    r.figure("03_change_distribution", "Figure 3. Distribution of monthly changes",
             f"The centre has many small or flat changes. The official index is exactly 100 in {zeros} "
             f"of {len(core)} rows. Large rises stretch the right side, so the median gives a useful centre.", 142)
    r.figure("04_city_spread", "Figure 4. Monthly changes by city",
             "A box shows the middle half of the changes and a line shows the median. Shymkent has a "
             "higher median, while Almaty has the most extreme positive case.", 132)
    summary = describe(core)
    rows = [
        (city, *[f"{summary.loc[(city, 'change_pct'), col]:.2f}" for col in
                 ["mean", "50%", "std", "min", "25%", "75%", "max"]])
        for city in CITIES
    ]
    r.table("Table 5. Descriptive statistics for monthly change (%)",
            ["City", "Mean", "Median", "SD", "Min", "Q1", "Q3", "Max"],
            rows, [.20, .12, .12, .11, .11, .11, .11, .12], "src/analysis.py, describe")

    r.page("CHAPTER 5  /  3 OF 4", "Relationships between measures")
    corr = correlation(core)
    r.figure("05_lag_scatter", "Figure 5. Current change and the previous month's change",
             f"The rank correlation is {corr.loc['Monthly change', 'Last change']:+.2f}. Points sit far "
             "from the fitted line, especially during large rises. The last change is a possible model input "
             "with limited information.", 170)
    r.figure("06_correlation", "Figure 6. Spearman rank correlations",
             f"Rent level and current monthly change have a correlation of {corr.loc['Rent level', 'Monthly change']:+.2f}. "
             "The chart describes patterns in the pooled rows. A correlation can come from common timing or other "
             "factors, so it cannot show a cause.", 206)
    r.page("CHAPTER 5  /  4 OF 4", "How we chose the charts")
    r.sub("Matplotlib for checking a single month")
    r.p("A line is useful for the long trend. In Figure 1 we set dates on the horizontal axis and "
        "tenge per square metre on the vertical axis. Matplotlib lets us keep the same colour for "
        "each city and control the exact time range. It is also useful for a quick check. We can draw "
        "a line at zero in Figure 7 and look for points far from that line.")
    r.sub("Seaborn for groups and patterns")
    r.p("A long line can hide a repeated pattern. Finding every October on a line chart and counting "
        "the rises takes time. For Figure 2 we first made a table of three cities and twelve months. "
        "Seaborn colours each cell by its share of rises. We wrote the actual counts inside the cells, "
        "so the reader can see how much evidence is behind each colour.")
    r.p("For the box plots in Figure 4, Seaborn takes a city name and a change column. It finds the "
        "middle half of each group and marks points outside the whiskers. We use Matplotlib to add "
        "a line at zero. This makes a small drop easier to see.")
    r.sub("Plotly for the live demo")
    r.p("On Overview, select 1Y and hover over a point to check the monthly estimate for the chosen flat size. "
        "A printed page cannot show every value at once, so the report keeps the full seven-year figure "
        "and the dashboard lets a renter choose a time range.")
    r.sub("Questions for the next chapter")
    r.p("August or September appears among the leading months in two cities. Is the overall share of "
        "rises higher in these two months? The boxes also have different widths. Do some cities usually "
        "have larger changes than others? We test these two questions across calendar years.")


def test_chapter(r, core, clean, tests):
    season, cities = tests["season"], tests["cities"]
    lo, hi = season["ci"]
    r.page("CHAPTER 6  /  1 OF 2", "Statistical tests and uncertainty")
    r.sub("Test 1 · August and September")
    r.p("Renters may want to know if prices often rise near the start of the school year. The months of "
        "August and September form one group. The other ten months form the comparison group. "
        "The dataset has no school or enrolment data, so the test can only check the timing.")
    r.p("<b>H0</b> · The yearly gap is symmetric around zero, with no seasonal advantage.<br/>"
        "<b>H1</b> · The yearly gap tends to be positive.")
    r.p("Within each city and year, we subtract the other-month rise rate from the August–September rate. "
        "We average the three city gaps for each year. We flip the signs of whole-year gaps in all 128 "
        "possible ways and compare the observed mean with this reference. Months and cities can share "
        "market events within a year. This test uses seven year blocks and assumes the blocks can be "
        "treated as independent, with symmetric gaps under H0.")
    rows = [(city, f"{season['by_city'][city][0]:.1f}%", f"{season['by_city'][city][1]:.1f}%",
             f"{season['by_city'][city][0] - season['by_city'][city][1]:+.1f} pp") for city in CITIES]
    r.table("Table 6. Share of months with a rise by city",
            ["City", "Aug–Sep", "Other months", "Gap"], rows,
            [.28, .23, .26, .23], "src/analysis.py, inference")
    r.p(f"The average gap was <b>{season['gap_pp']:+.1f} percentage points</b>. One-sided p = {season['p']:.4f}. "
        f"Holm-adjusted p = {season['p_holm']:.4f}. We set the 5% level for the two tests. We would reject "
        "a null if its adjusted p were below 0.05. The study gives limited evidence for a shared seasonal pattern.")
    r.p(f"We drew 10,000 bootstrap samples of seven whole years with replacement. The 95% percentile interval "
        f"for the gap is {lo:+.1f} to {hi:+.1f} points. This interval is unadjusted and uses a different method "
        "from the sign-flip test. Seven years make both results sensitive to individual years.")

    r.page("CHAPTER 6  /  2 OF 2", "Change sizes across cities")
    r.sub("Test 2 · Typical size of a move")
    r.p("<b>H0</b> · The yearly city ranks of typical absolute change can be swapped within a year.<br/>"
        "<b>H1</b> · At least one city tends to have a different rank.")
    r.p("We take the median absolute monthly change for each city in each year. The Friedman test compares "
        "the ranks of the three paired city values within each year. A median limits the effect of a single "
        "spike. The reference p-value comes from 30,000 random swaps of city labels inside years. "
        "This avoids using a large-sample approximation for seven blocks.")
    typical = ", ".join(f"{city} {cities['median_by_city'][city]:.2f}%" for city in CITIES)
    r.p(f"The median of those seven annual medians was {typical}. The Friedman statistic was "
        f"Q = {cities['q']:.2f}, with adjusted p = {cities['p_holm']:.3f}. Kendall's W, a measure between "
        f"0 and 1, was {cities['kendall_w']:.2f}. The study gives limited evidence of a stable city order for the size of a move.")
    r.sub("Do the choices change the story?")
    remaining = core.loc[~core["iqr_flag"]]
    history = clean[clean.year <= END]
    longer = peak_months(seasonal_table(history))
    shymkent, count = month_summary(longer, "Shymkent")
    r.p(f"The August–September gap was {seasonal_gap(history).mean():+.1f} points in 2017–2025 and "
        f"{seasonal_gap(remaining).mean():+.1f} points after leaving out {int(core['iqr_flag'].sum())} flagged "
        f"main-period rows. These are descriptive checks. On the longer period, Shymkent's leading months were "
        f"{shymkent} ({count}). The direction of the pooled gap held, while month rankings depended on the time period.")
    r.sub("How to read a p-value")
    r.p("A p-value asks how unusual the result would be if the null model and its assumptions held. It "
        "does not give the chance that the null is true. A false alarm is a Type I error. Missing a real "
        "difference is a Type II error. Keeping the number of tests small and adjusting both p-values "
        "reduces false alarms. With few years, the tests may also miss important differences.")


def model_chapter(r, model, outcomes):
    ridge, zero = model["regression"], model["regression_baseline"]
    logistic, majority = model["classification"], model["classification_baseline"]
    r.page("CHAPTER 7  /  1 OF 3", "Regression and classification")
    r.p("The prediction is made for one city and one future index update. Regression predicts how large "
        "the monthly change will be. Classification predicts if the change will be above zero. The simple "
        "regression rule assumes 0% change. The simple classifier always predicts the most common label in "
        "the training data, which was no rise.")
    r.table("Table 7. Time split and model selection", ["Step", "Period", "Role"], [
        ("Training set", "2019–2023", f"{model['train_n']} city-months."),
        ("Validation", "2021, 2022, 2023", "One year at a time. Each fold trains only on earlier years."),
        ("Test set", "2024–2025", f"{model['test_n']} city-months used after selecting settings."),
    ], [.25, .28, .47], "src/models.py, fit_and_score")
    r.sub("What the model can see")
    r.p("The inputs are city, the calendar position, the last published rent level, the last monthly change "
        "and the mean of the last three changes. The prediction uses past values as they become available. "
        "For example, the model can use a published April value to predict May during the test. The model "
        "stays fixed after training.")
    r.sub("Preventing information leaks")
    r.p("The current month index, current level, current rise flag and any future value stay outside the "
        "inputs. The pipeline fits the encoding and scaling using training rows in each fold. We keep all "
        "cities from each month on the same side of a split.")
    r.sub("Small search for settings")
    r.p(f"Ridge tried four penalty values. The lowest validation MAE was {model['ridge_cv_mae']:.2f} points "
        f"at alpha = {model['ridge_alpha']:g}. Logistic regression tried four values of C. "
        f"Its best mean validation F1 was {model['logistic_cv_f1']:.2f} at C = {model['logistic_c']:g}. "
        "The goal was a short, easy-to-check model search.")

    r.page("CHAPTER 7  /  2 OF 3", "How large will the change be?")
    r.table("Table 8. Regression scores on the test set", ["Rule", "MAE (pp)", "RMSE (pp)", "R²"], [
        ("No change", f"{zero['mae']:.2f}", f"{zero['rmse']:.2f}", f"{zero['r2']:.2f}"),
        ("Ridge", f"{ridge['mae']:.2f}", f"{ridge['rmse']:.2f}", f"{ridge['r2']:.2f}"),
    ], [.35, .22, .22, .21], "src/models.py, regression_scores")
    improvement = 100 * (1 - ridge["mae"] / zero["mae"])
    r.p(f"Ridge reduced MAE by {improvement:.0f}% compared with the no-change rule. MAE gives the average "
        "size of an error. RMSE gives extra weight to large errors. R² compares squared prediction errors "
        "with variation around the test mean. The modest Ridge R² leaves much of the variation unexplained.")
    worst = outcomes.loc[outcomes["residual"].abs().idxmax()]
    r.figure("07_regression_residuals", "Figure 7. Ridge residuals on the 2024–2025 test set",
             f"The largest absolute error was {abs(worst['residual']):.2f} points in {worst['city']} in "
             f"{worst['date']:%B %Y}. The actual change was {worst['change_pct']:+.1f}% and the model expected "
             f"{worst['prediction']:+.2f}%. The model gives a rough range for ordinary months and can miss large jumps.", 188)
    r.p("The residual is actual change minus predicted change. A positive number means the model "
        "underestimated the rise or overestimated a fall. The cloud shows that most predictions cover a "
        "narrow range. The project has too few examples of abrupt rises to learn them well.")

    r.page("CHAPTER 7  /  3 OF 3", "Will rent rise?")
    r.table("Table 9. Classification scores on the test set",
            ["Rule", "Precision", "Recall", "F1", "ROC-AUC", "Bal. acc."], [
        ("Training majority", *[f"{majority[key]:.2f}" for key in ["precision", "recall", "f1", "roc_auc", "balanced_accuracy"]]),
        ("Always rise", *[f"{model['always_rise'][key]:.2f}" for key in ["precision", "recall", "f1", "roc_auc", "balanced_accuracy"]]),
        ("Logistic", *[f"{logistic[key]:.2f}" for key in ["precision", "recall", "f1", "roc_auc", "balanced_accuracy"]]),
    ], [.25, .16, .13, .12, .17, .17], "src/models.py, classification_scores")
    true_neg, false_pos = logistic["confusion"][0]
    false_neg, true_pos = logistic["confusion"][1]
    r.p(f"There were {model['positive_in_test']} actual rises among {model['test_n']} test rows. F1 combines "
        "precision (how many alerts were right) and recall (how many actual rises were found). The majority "
        "rule issued zero rise alerts. AUC looks at how well a model ranks cases across different cut-offs.")
    r.figure("08_confusion_matrix", "Figure 8. Logistic confusion matrix at the 0.50 cut-off",
             f"The model found {true_pos} rises and missed {false_neg}. It correctly marked {true_neg} cases "
             f"with no rise and sent {false_pos} false alerts. AUC of {logistic['roc_auc']:.2f} shows weak separation.", 198)
    r.p("Always predicting a rise had a higher F1 than the model because rises were common. "
        "Balanced accuracy weights both classes equally. The model was close to one half, "
        "which makes it a weak guide for sending alerts.")


def final_chapter(r, clean, core, peaks, tests, model):
    r.page("CHAPTER 8  /  1 OF 2", "Results and limits")
    months = [month_summary(peaks, city) for city in CITIES]
    r.p(f"Rent rose most often in {months[0][0]} in Almaty, and in {months[1][0]} in Astana. "
        f"In Shymkent, {months[2][0]} rose in {months[2][1]} years. The study found a positive pooled "
        "August–September gap and limited statistical evidence for a stable shared pattern.")
    r.p("The tests give little evidence that one city usually has larger changes. Ridge improved on "
        "the no-change rule in both periods. The classifier missed many rises and gave false alerts.")
    r.sub("Four actions for renters")
    r.p("1. Start checking Shymkent listings before October if the move date is flexible.<br/>"
        "2. Use Rent calendar to check the month you plan to move. See Project for the full counts.<br/>"
        "3. Compare actual asking rents by area and size when setting a budget.<br/>"
        "4. Treat the model scores as practice estimates and check fresh listings before deciding.")
    r.sub("Limits in the source and design")
    r.p("The series uses a sample of asking prices and city averages. An individual renter may pay a "
        "different amount. The data lack district, room count, lease details and renter demand. They also "
        "lack a direct measure of the start of the school term or a count of the listings in each row.")
    r.p("Price levels are in nominal KZT. Published level ratios can differ from the official index. "
        "For example, Astana's published level is 4,815 KZT/m² in December 2023 and 4,140 in January 2024, "
        "while the January 2024 index is 100. The main calendar follows the official index in such cases. "
        "Seven years give only seven observations for any city-month cell, and market conditions can change.")
    r.sub("What changed in October 2026?")
    r.p("After seven October rises in Shymkent, the next October index fell by 1.5%. "
        "The new result shows why a renter should check current listings. The planner uses an observed "
        "city price or the amount in a real offer. Page 22 shows a worked example.")

    r.p("A next study could compare districts and flat sizes, track publication dates and repeat the "
        "test on a new full year. This would show how much of a monthly change comes from the mix of listings.")
    r.page("CHAPTER 8  /  2 OF 2", "Reproducibility and AI use")
    r.p("Install Python 3.12 and the pinned packages in requirements.txt. On Windows, the built-in "
        "tar.exe reads the older RAR archives. On other systems, use bsdtar. From the project root, run "
        "<b>python -m pip install -r requirements.txt</b> and <b>python build_project.py</b>.")
    r.table("Table 10. What the build reads and writes", ["Step", "Where to check"], [
        ("Read official releases", "data/raw/monthly and data/raw/manifest.csv"),
        ("Check, merge and transform", "src/data.py and data/processed/rent_monthly.csv"),
        ("Run tests and models", "src/analysis.py, src/models.py and data/processed/results.json"),
        ("Render charts and PDF", "src/figures.py, src/report.py and reports/"),
        ("Build the dashboard", "src/dashboard.py and dashboard/index.html"),
    ], [.42, .58], "build_project.py, main")
    r.p(f"The seed is 42. The build verifies each original file against the SHA-256 stored in the manifest. "
        f"The processed panel has {len(clean)} rows and the main analysis has {len(core)}. Open the HTML page "
        "directly for the dashboard. It works offline with the included Plotly file and figures.")
    r.sub("Use of AI")
    r.p("We used ChatGPT to find official releases, write and run Python code, build the dashboard, "
        "create the city illustrations and draft the report. The figures and scores come from the saved "
        "monthly tables. Our team chose the question and the three cities.")
    r.sub("Team roles for review and presentation")
    r.p(f"<b>{TEAM[0]}</b> · Explain the problem, trace a price to its source and check the data cleaning.<br/>"
        f"<b>{TEAM[1]}</b> · Check the rise counts, show the calendar and explain both tests.<br/>"
        f"<b>{TEAM[2]}</b> · Compare model errors, test two offers in the planner and discuss the next pilot.")


def supplementary(r, model, core, clean):
    r.page("REFERENCES", "Sources")
    r.link("Bureau of National Statistics of Kazakhstan. Monthly housing price tables.", SOURCE)
    r.p("Original releases from January 2017 to November 2026, accessed by 19 December 2026. "
        "The manifest lists the original download link for each month.", r.small)
    r.link("Bureau of National Statistics of Kazakhstan. About using the data.", "https://stat.gov.kz/en/description/")
    r.link("Bureau of National Statistics of Kazakhstan. Housing prices in May 2025 and publication notes.", METHODS)
    r.link("pandas development team. pandas user guide.", "https://pandas.pydata.org/docs/user_guide/")
    r.link("SciPy community. Friedman test reference.", "https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.friedmanchisquare.html")
    r.link("scikit-learn developers. Time series validation and splitting.", "https://scikit-learn.org/stable/modules/cross_validation.html#time-series-split")
    r.link("scikit-learn developers. Model evaluation.", "https://scikit-learn.org/stable/modules/model_evaluation.html")
    r.link("Matplotlib developers. Matplotlib documentation.", "https://matplotlib.org/stable/")
    r.link("Waskom, M. L. (2021). seaborn · statistical data visualization.", "https://doi.org/10.21105/joss.03021")
    r.link("Plotly. Python graphing library documentation.", "https://plotly.com/python/")
    r.link("Manrope typeface and licence.", "https://github.com/google/fonts/tree/main/ofl/manrope")
    r.link("Lucide icons and licence.", "https://lucide.dev/license")
    r.p("The three city illustrations show local landmarks. All charts use the original statistical data.", r.small)
    r.p("Course material · Final Project Instruction for Students, Introduction to Data Science, ANL6301.", r.small)

    r.page("APPENDIX", "Coverage and full scores")
    r.table("Table A1. Course checklist", ["Requirement", "Evidence"], [
        ("Question, stakeholder, scope", "Chapter 1 and Project · Data"),
        ("Import, types and profile", "Chapter 2 and raw manifest"),
        ("Missing values, duplicates and outliers", "Chapter 3 and Project · Data"),
        ("Group, pivot, join and encoding", "Chapter 4 and Python pipeline"),
        ("EDA, six visual forms, two or more libraries", "Chapter 5 and dashboard"),
        ("Two tests and a bootstrap interval", "Chapter 6"),
        ("Regression and classification with baselines", "Chapter 7 and score files"),
        ("No target leaks, time split and tuning", "Chapter 7 and src/models.py"),
        ("Code, clean build, versions and saved figures", "Chapter 8 and README.md"),
        ("AI disclosure and source links", "Chapter 8 and Sources"),
    ], [.55, .45], "build_project.py, main")
    c = model["classification"]
    b = model["classification_baseline"]
    rows = [
        (name, f"{b[key]:.3f}", f"{c[key]:.3f}") for key, name in [
            ("accuracy", "Accuracy"), ("balanced_accuracy", "Balanced accuracy"),
            ("precision", "Precision"), ("recall", "Recall"), ("f1", "F1"), ("roc_auc", "ROC-AUC"),
        ]
    ]
    r.table("Table A2. Classification metrics on all 72 test rows",
            ["Metric", "Training majority", "Logistic"], rows,
            [.40, .34, .26], "src/models.py, classification_scores")
    r.p("The clean build uses Python scripts. Full metrics, confusion matrices and per-row predictions "
        "are in results.json and test_predictions.csv.", r.small)

    r.page("APPENDIX", "Detailed rent tables")
    calendar = seasonal_table(core)
    calendar["result"] = calendar.apply(
        lambda row: f"{row['rises']}/{row['years']} ({row['median_change']:+.2f}%)", axis=1,
    )
    view = calendar.pivot(index="month_number", columns="city", values="result")
    month_labels = calendar.drop_duplicates("month_number").set_index("month_number")["month_name"]
    r.p("Each cell shows the number of years with a rise and the median change across all seven years. "
        "A small median can appear in a month with a high rise count.")
    r.table("Table A3. Rise count and median change, 2019–2025", ["Month", *CITIES],
            [(month_labels[i], *[view.loc[i, city] for city in CITIES]) for i in view.index],
            [.22, .26, .26, .26], "src/analysis.py, seasonal_table")
    summary = describe(core)
    r.table("Table A4. Rent levels by city (KZT per m²)", ["City", "Mean", "Median", "SD", "Min", "Q1", "Q3", "Max"], [
        (city, *[f"{summary.loc[(city, 'rent_kzt_m2'), col]:,.0f}"
                 for col in ["mean", "50%", "std", "min", "25%", "75%", "max"]])
        for city in CITIES
    ], [.20, .12, .12, .11, .11, .11, .11, .12], "src/analysis.py, describe")


    r.page("APPENDIX  /  QALARENT", "What happened in 2026?")
    update = model["update"]
    recent = clean[clean.year > END]
    october = recent[(recent.month == "2026-10") & (recent.city == "Shymkent")].iloc[0]
    r.p(f"The next {update['test_n']} city-months cover January to November 2026. We left the model "
        "settings and fitted values unchanged. Each new prediction uses the earlier monthly observations "
        "available in the files. This is a test with historical data. Actual publication dates may limit live use.")
    r.table("Table A5. Same models on later observations", ["Measure", "2024–2025", "Jan–Nov 2026"], [
        (title, f"{model[key][metric]:.3f}", f"{update[key][metric]:.3f}")
        for title, key, metric in [
            ("No change · MAE (pp)", "regression_baseline", "mae"),
            ("Ridge · MAE (pp)", "regression", "mae"),
            ("Always rise · F1", "always_rise", "f1"),
            ("Logistic · F1", "classification", "f1"),
            ("Logistic · ROC AUC", "classification", "roc_auc"),
        ]
    ], [.46, .26, .28], "src/models.py, evaluate")
    r.p(f"Ridge still had a smaller error than the zero-change rule. Its advantage fell to "
        f"{update['regression_baseline']['mae'] - update['regression']['mae']:.2f} points. The classifier "
        f"ranked rises poorly. In Shymkent the October index was {october.rent_index:.1f}, a change of "
        f"{october.change_pct:+.1f}% after seven October rises in 2019–2025.")
    r.sub("Which flat is easier to move into?")
    prices = recent[recent.month == "2026-11"].set_index("city").rent_kzt_m2
    r.p(f"At {prices['Shymkent']:,.0f} KZT per m², a 45 m² flat in Shymkent comes to about "
        f"{45 * prices['Shymkent']:,.0f} KZT a month. For the same size the amounts are "
        f"{45 * prices['Almaty']:,.0f} in Almaty and {45 * prices['Astana']:,.0f} in Astana.")
    r.p("Consider two example offers. At 220,000 KZT with a one-month deposit, two renters need "
        "440,000 KZT at the start. At 230,000 KZT with no deposit, they need 230,000 KZT. "
        "The second option needs 210,000 less up front and costs 10,000 more each month. "
        "The first deposit may be returned.")
    r.sub("A pilot with a university housing office")
    r.p("Ask students to compare two offers with and without the planner. Measure time and errors in "
        "the total due at move-in. If it helps, test a paid monthly city report for housing offices. "
        "The free calculator stays open to students. Demand and willingness to pay still need testing.")

    r.page("APPENDIX  /  COURSE REQUIREMENTS", "Submission checklist")
    checks = {
        "Project files": [
            "PDF report with Chapters 1–8",
            "Interactive dashboard",
            "Archive with source code and data",
            "README and pinned requirements",
            "Full run in a new Python process",
        ],
        "Course methods": [
            "Research question and people who need the answer",
            "Data import and profiling",
            "Checks for repeated rows, missing values, outliers and types",
            "Grouping, pivot tables, features and encoding",
            "Exploration and descriptive statistics",
            "At least six charts and two chart libraries",
            "Confidence interval from bootstrap samples",
            "Two tests with H0, H1 and a decision",
            "Regression with error checks and limits",
            "Classification with baselines, time split, metrics and tuning",
            "How the model avoids data leakage",
            "Original data, fixed seed and relative paths",
        ],
        "Consistency": [
            "The code, report and dashboard share the main results",
            "Charts have captions and are saved by the code",
            "Sources for data and methods",
            "Use of AI described in Chapter 8",
        ]
    }
    check_style = ParagraphStyle("Check", parent=r.body, fontSize=10.2, leading=15, spaceAfter=5)
    for heading, items in checks.items():
        r.sub(heading)
        for item in items:
            r.p('<font color="#2759dc">☑</font>   ' + item, check_style)


def build_report(clean, core, peaks, profile, tests, model, outcomes):
    report = Report()
    cover_and_contents(report, core, peaks, model, tests)
    data_chapters(report, clean, core, profile)
    exploration(report, core, peaks)
    test_chapter(report, core, clean, tests)
    model_chapter(report, model, outcomes)
    final_chapter(report, clean, core, peaks, tests, model)
    supplementary(report, model, core, clean)
    report.write()
