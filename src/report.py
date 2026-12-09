from pathlib import Path
from typing import Any

import pandas as pd
from openpyxl import load_workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


OUTPUT_DIR = Path(__file__).resolve().parents[1] / "output"
CSV_PATH = OUTPUT_DIR / "whitmore_products.csv"
EXCEL_PATH = OUTPUT_DIR / "whitmore_price_report.xlsx"


def _style_sheet(ws) -> None:
    header_fill = PatternFill("solid", fgColor="17365D")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    thin_border = Border(
        bottom=Side(style="thin", color="D9E2F3")
    )

    for cell in ws[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    ws.row_dimensions[1].height = 28

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="center")

    for column in ws.columns:
        max_length = max(len(str(cell.value or "")) for cell in column)
        width = min(max(max_length + 2, 12), 42)
        ws.column_dimensions[get_column_letter(column[0].column)].width = width


def _build_summary(products: list[dict[str, Any]], changes: list[dict[str, Any]]) -> pd.DataFrame:
    prices = [float(item["price"]) for item in products]
    return pd.DataFrame(
        [
            {"Metric": "Products monitored", "Value": len(products)},
            {"Metric": "Average price", "Value": round(sum(prices) / len(prices), 2) if prices else 0},
            {"Metric": "Lowest price", "Value": min(prices) if prices else 0},
            {"Metric": "Highest price", "Value": max(prices) if prices else 0},
            {"Metric": "Price changes", "Value": len(changes)},
        ]
    )


def build_reports(
    products: list[dict[str, Any]],
    changes: list[dict[str, Any]],
) -> tuple[Path, Path]:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    products_df = pd.DataFrame(products)

    # Add price-change columns to the main Products sheet.
    # The change list contains only products whose price changed on this run.
    change_map = {item["url"]: item for item in changes}
    if not products_df.empty:
        products_df["previous_price"] = products_df["url"].map(
            lambda url: change_map.get(url, {}).get("old_price")
        )
        products_df["price_change"] = products_df["url"].map(
            lambda url: change_map.get(url, {}).get("change", 0.0)
        )
        products_df["change_percent"] = products_df["url"].map(
            lambda url: change_map.get(url, {}).get("change_percent", 0.0)
        )
        products_df["change_status"] = products_df["url"].map(
            lambda url: (
                "Price Decreased" if change_map.get(url, {}).get("change", 0) < 0
                else "Price Increased" if change_map.get(url, {}).get("change", 0) > 0
                else "No Change"
            )
        )
    changes_df = pd.DataFrame(
        changes,
        columns=[
            "name",
            "url",
            "old_price",
            "new_price",
            "change",
            "change_percent",
        ],
    )
    summary_df = _build_summary(products, changes)

    products_df.to_csv(CSV_PATH, index=False)

    with pd.ExcelWriter(EXCEL_PATH, engine="openpyxl") as writer:
        summary_df.to_excel(writer, sheet_name="Summary", index=False)
        products_df.to_excel(writer, sheet_name="Products", index=False)
        changes_df.to_excel(writer, sheet_name="Price Changes", index=False)

    workbook = load_workbook(EXCEL_PATH)

    for ws in workbook.worksheets:
        _style_sheet(ws)

    summary = workbook["Summary"]
    summary["A1"].font = Font(bold=True, color="FFFFFF")
    for row in range(2, summary.max_row + 1):
        if summary.cell(row, 1).value in {
            "Average price",
            "Lowest price",
            "Highest price",
        }:
            summary.cell(row, 2).number_format = '£#,##0.00'

    products_ws = workbook["Products"]
    price_col = None
    for cell in products_ws[1]:
        if cell.value == "price":
            price_col = cell.column
            break

    # Keep long product names readable.
    for cell in products_ws[1]:
        if cell.value == "name":
            for row in range(2, products_ws.max_row + 1):
                products_ws.cell(row, cell.column).alignment = Alignment(
                    vertical="center", wrap_text=True
                )
            products_ws.column_dimensions[get_column_letter(cell.column)].width = 48
            break

    if price_col and products_ws.max_row > 1:
        for row in range(2, products_ws.max_row + 1):
            products_ws.cell(row, price_col).number_format = '£#,##0.00'

    # Format price-change columns in the main Products sheet.
    products_headers = {cell.value: cell.column for cell in products_ws[1]}
    for header in ("previous_price", "price_change"):
        col = products_headers.get(header)
        if col:
            for row in range(2, products_ws.max_row + 1):
                products_ws.cell(row, col).number_format = '£#,##0.00;[Red]-£#,##0.00'

    change_percent_col = products_headers.get("change_percent")
    if change_percent_col:
        for row in range(2, products_ws.max_row + 1):
            products_ws.cell(row, change_percent_col).number_format = '0.00'
            products_ws.cell(row, change_percent_col).value = products_ws.cell(row, change_percent_col).value / 100 if products_ws.cell(row, change_percent_col).value is not None else None

    status_col = products_headers.get("change_status")
    if status_col:
        for row in range(2, products_ws.max_row + 1):
            products_ws.cell(row, status_col).alignment = Alignment(horizontal="center")

    changes_ws = workbook["Price Changes"]

    # Make product URLs clickable in Excel.
    for ws in (products_ws, changes_ws):
        for cell in ws[1]:
            if cell.value == "url":
                url_col = cell.column
                for row in range(2, ws.max_row + 1):
                    cell = ws.cell(row, url_col)
                    if cell.value:
                        cell.hyperlink = str(cell.value)
                        cell.style = "Hyperlink"
                break

    # Make the summary look like a compact dashboard.
    summary.column_dimensions["A"].width = 24
    summary.column_dimensions["B"].width = 18
    summary["A1"].font = Font(bold=True, color="FFFFFF", size=11)
    summary["B1"].font = Font(bold=True, color="FFFFFF", size=11)
    for row in range(2, summary.max_row + 1):
        summary.cell(row, 1).font = Font(bold=True, size=11)
        summary.cell(row, 2).font = Font(bold=True, size=11)
        summary.cell(row, 2).alignment = Alignment(horizontal="right")
        summary.row_dimensions[row].height = 24

    for cell in changes_ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")

    for row in range(2, changes_ws.max_row + 1):
        changes_ws.cell(row, 3).number_format = '£#,##0.00'
        changes_ws.cell(row, 4).number_format = '£#,##0.00'
        changes_ws.cell(row, 5).number_format = '£#,##0.00'
        changes_ws.cell(row, 6).number_format = '0.00'

    # Keep the chart readable by showing the ten lowest-priced products.
    if products and price_col:
        name_col = None
        for cell in products_ws[1]:
            if cell.value == "name":
                name_col = cell.column
                break

        if name_col:
            chart = BarChart()
            chart.type = "bar"
            chart.style = 10
            chart.title = "Lowest-Priced Products"
            chart.y_axis.title = "Product"
            chart.x_axis.title = "Price (£)"
            chart.height = 8
            chart.width = 15

            sorted_rows = sorted(
                range(2, products_ws.max_row + 1),
                key=lambda row: float(products_ws.cell(row, price_col).value or 0),
            )[:10]

            chart_sheet = workbook.create_sheet("Chart Data")
            chart_sheet.append(["Product", "Price"])
            for row in sorted_rows:
                chart_sheet.append([
                    products_ws.cell(row, name_col).value,
                    products_ws.cell(row, price_col).value,
                ])
            chart_sheet.sheet_state = "hidden"

            chart_data = Reference(
                chart_sheet,
                min_col=2,
                min_row=1,
                max_row=chart_sheet.max_row,
            )
            chart_categories = Reference(
                chart_sheet,
                min_col=1,
                min_row=2,
                max_row=chart_sheet.max_row,
            )
            chart.add_data(chart_data, titles_from_data=True)
            chart.set_categories(chart_categories)
            chart.legend = None
            summary.add_chart(chart, "D2")

    # A line chart becomes useful once there is price history.
    history = workbook.create_sheet("Price History")
    history.append(["Product", "Date", "Price"])
    for row in history[1]:
        row.font = Font(bold=True, color="FFFFFF")
        row.fill = PatternFill("solid", fgColor="1F4E78")

    # Keep the sheet ready for historical data without creating fake history.
    history.freeze_panes = "A2"
    history.column_dimensions["A"].width = 45
    history.column_dimensions["B"].width = 22
    history.column_dimensions["C"].width = 14

    workbook.save(EXCEL_PATH)
    return CSV_PATH, EXCEL_PATH
