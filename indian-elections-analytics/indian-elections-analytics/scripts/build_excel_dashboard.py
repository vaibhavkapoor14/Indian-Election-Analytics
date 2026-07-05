"""
build_excel_dashboard.py

Builds excel/indian_elections_dashboard.xlsx:
  - Party_Seat_Tally : seats/share per party per year (data + bar chart)
  - Turnout_Trends    : national turnout trend (data + line chart)
  - State_Summary     : per-state per-year summary table
  - Gender_Rep        : candidate/winner gender split (data + bar chart)
  - Dashboard         : KPI summary sheet with formulas referencing the above

Uses openpyxl so formulas remain live/editable in Excel (recalculated via
scripts/recalc.py from the xlsx skill before delivery).

Usage:
    python3 build_excel_dashboard.py --curated ../data/curated --out ../excel/indian_elections_dashboard.xlsx
"""
import argparse
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows

HEADER_FILL = PatternFill("solid", start_color="1F3864", end_color="1F3864")
HEADER_FONT = Font(name="Arial", bold=True, color="FFFFFF")
BODY_FONT = Font(name="Arial", size=10)
TITLE_FONT = Font(name="Arial", bold=True, size=14, color="1F3864")
THIN = Side(style="thin", color="D9D9D9")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def write_df(ws, df, start_row=1, start_col=1):
    for j, col_name in enumerate(df.columns):
        cell = ws.cell(row=start_row, column=start_col + j, value=col_name)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center")
        cell.border = BORDER
    for i, row in enumerate(dataframe_to_rows(df, index=False, header=False), start=start_row + 1):
        for j, value in enumerate(row):
            cell = ws.cell(row=i, column=start_col + j, value=value)
            cell.font = BODY_FONT
            cell.border = BORDER
    for j, col_name in enumerate(df.columns):
        width = max(12, min(32, int(df[col_name].astype(str).str.len().max() if len(df) else 10) + 2,
                             len(str(col_name)) + 4))
        ws.column_dimensions[get_column_letter(start_col + j)].width = width
    return start_row + len(df)  # last data row


def add_title(ws, text, cell="A1"):
    ws[cell] = text
    ws[cell].font = TITLE_FONT


def build_party_seat_tally_sheet(wb, df):
    ws = wb.create_sheet("Party_Seat_Tally")
    add_title(ws, "Party Seat Tally by Election Year")
    last_row = write_df(ws, df, start_row=3)

    latest_year = df["year"].max()
    sub = df[df["year"] == latest_year].sort_values("seats_won", ascending=False)
    start = last_row + 3
    ws.cell(row=start, column=1, value=f"Latest Election ({latest_year}) Seat Share").font = Font(
        name="Arial", bold=True, size=12)
    chart_data_start = start + 1
    for i, (_, row) in enumerate(sub.iterrows()):
        ws.cell(row=chart_data_start + i, column=1, value=row["party_name"])
        ws.cell(row=chart_data_start + i, column=2, value=row["seats_won"])

    chart = BarChart()
    chart.title = f"Seats Won by Party — {latest_year}"
    chart.y_axis.title = "Seats"
    chart.x_axis.title = "Party"
    data = Reference(ws, min_col=2, min_row=chart_data_start, max_row=chart_data_start + len(sub) - 1)
    cats = Reference(ws, min_col=1, min_row=chart_data_start, max_row=chart_data_start + len(sub) - 1)
    chart.add_data(data, titles_from_data=False)
    chart.set_categories(cats)
    chart.series[0].tx = None
    chart.legend = None
    chart.width, chart.height = 24, 12
    ws.add_chart(chart, f"E3")
    return ws


def build_turnout_trends_sheet(wb, df):
    ws = wb.create_sheet("Turnout_Trends")
    add_title(ws, "National & Regional Turnout Trends")
    last_row = write_df(ws, df, start_row=3)

    chart = LineChart()
    chart.title = "National Average Turnout % by Year"
    chart.y_axis.title = "Turnout %"
    chart.x_axis.title = "Year"
    year_col = df.columns.get_loc("year") + 1
    turnout_col = df.columns.get_loc("national_avg_turnout_pct") + 1
    data = Reference(ws, min_col=turnout_col, min_row=3, max_row=last_row)
    cats = Reference(ws, min_col=year_col, min_row=4, max_row=last_row)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.width, chart.height = 20, 10
    ws.add_chart(chart, "K3")
    return ws


def build_state_summary_sheet(wb, df):
    ws = wb.create_sheet("State_Summary")
    add_title(ws, "State-wise Summary by Election Year")
    write_df(ws, df, start_row=3)
    return ws


def build_gender_rep_sheet(wb, df):
    ws = wb.create_sheet("Gender_Rep")
    add_title(ws, "Candidate & Winner Gender Representation")
    last_row = write_df(ws, df, start_row=3)

    winners_pivot = df.pivot(index="year", columns="gender", values="winners").reset_index()
    start = last_row + 3
    ws.cell(row=start, column=1, value="Winners by Gender (pivot)").font = Font(name="Arial", bold=True, size=12)
    pivot_start = start + 1
    for j, col in enumerate(winners_pivot.columns):
        ws.cell(row=pivot_start, column=1 + j, value=col).font = HEADER_FONT
        ws.cell(row=pivot_start, column=1 + j).fill = HEADER_FILL
    for i, row in enumerate(winners_pivot.itertuples(index=False), start=1):
        for j, val in enumerate(row):
            ws.cell(row=pivot_start + i, column=1 + j, value=val)

    chart = BarChart()
    chart.type = "col"
    chart.grouping = "clustered"
    chart.title = "Winners by Gender per Election Year"
    n_rows = len(winners_pivot)
    n_cols = len(winners_pivot.columns)
    data = Reference(ws, min_col=2, max_col=n_cols, min_row=pivot_start, max_row=pivot_start + n_rows)
    cats = Reference(ws, min_col=1, min_row=pivot_start + 1, max_row=pivot_start + n_rows)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.width, chart.height = 20, 10
    ws.add_chart(chart, f"A{pivot_start + n_rows + 3}")
    return ws


def build_dashboard_sheet(wb, latest_year):
    ws = wb.create_sheet("Dashboard", 0)
    add_title(ws, "Indian Elections Analytics — Executive Dashboard", "A1")
    ws["A2"] = "Synthetic demo dataset — see README for data provenance"
    ws["A2"].font = Font(name="Arial", italic=True, size=9, color="808080")

    row = 4
    ws.cell(row=row, column=1, value="KPI").font = HEADER_FONT
    ws.cell(row=row, column=1).fill = HEADER_FILL
    ws.cell(row=row, column=2, value="Value").font = HEADER_FONT
    ws.cell(row=row, column=2).fill = HEADER_FILL
    row += 1
    ws.cell(row=row, column=1, value="Latest Election Year")
    ws.cell(row=row, column=2, value=latest_year)
    row += 1
    ws.cell(row=row, column=1, value="Total Seats (latest year)")
    ws.cell(row=row, column=2, value=f"=SUMIFS(Party_Seat_Tally!F:F,Party_Seat_Tally!A:A,B{row-1})")
    row += 1
    ws.cell(row=row, column=1, value="National Avg Turnout % (latest year)")
    ws.cell(row=row, column=2, value=f"=INDEX(Turnout_Trends!C:C,MATCH(B{row-2},Turnout_Trends!A:A,0))")
    row += 1
    ws.cell(row=row, column=1, value="Parties Contesting (latest year)")
    ws.cell(row=row, column=2, value=f"=COUNTIFS(Party_Seat_Tally!A:A,B{row-3})")

    ws.column_dimensions["A"].width = 38
    ws.column_dimensions["B"].width = 20
    for r in range(4, row + 1):
        ws.cell(row=r, column=1).border = BORDER
        ws.cell(row=r, column=2).border = BORDER
        ws.cell(row=r, column=1).font = BODY_FONT if r > 4 else HEADER_FONT
        ws.cell(row=r, column=2).font = BODY_FONT if r > 4 else HEADER_FONT

    ws["A" + str(row + 3)] = "See Party_Seat_Tally, Turnout_Trends, State_Summary, Gender_Rep sheets for full detail and charts."
    ws["A" + str(row + 3)].font = Font(name="Arial", italic=True, size=9, color="808080")
    return ws


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--curated", default="../data/curated")
    parser.add_argument("--out", default="../excel/indian_elections_dashboard.xlsx")
    args = parser.parse_args()

    party_seat_tally = pd.read_csv(f"{args.curated}/party_seat_tally.csv")
    turnout_trends = pd.read_csv(f"{args.curated}/turnout_trends.csv")
    state_summary = pd.read_csv(f"{args.curated}/state_summary.csv")
    gender_rep = pd.read_csv(f"{args.curated}/gender_representation.csv")

    wb = Workbook()
    wb.remove(wb.active)

    build_party_seat_tally_sheet(wb, party_seat_tally)
    build_turnout_trends_sheet(wb, turnout_trends)
    build_state_summary_sheet(wb, state_summary)
    build_gender_rep_sheet(wb, gender_rep)
    build_dashboard_sheet(wb, int(party_seat_tally["year"].max()))

    wb.save(args.out)
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
