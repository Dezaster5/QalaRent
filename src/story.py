"""Shared facts and labels for the PDF and dashboard."""

SOURCE = "https://stat.gov.kz/ru/industries/economy/prices/spreadsheets/"
METHODS = "https://stat.gov.kz/ru/news/izmenenie-tsen-i-kuplya-prodazha-na-rynke-zhilya-v-mae-2025-goda/"
TITLE = "When Does Rent Usually Go Up?"
SUBTITLE = "A seasonal study of Almaty, Astana, and Shymkent"
TEAM = ["Tusupkali Miras", "Chorshanbiev Dilshod", "Nasimov Temur"]
GROUP = "IT2-2312 Group"
DATE = "19 December 2026"


def month_summary(peaks, city):
    city_rows = peaks[peaks["city"].eq(city)]
    months = ", ".join(city_rows["month_name"])
    row = city_rows.iloc[0]
    return months, f"{int(row.rises)}/{int(row.years)}"
