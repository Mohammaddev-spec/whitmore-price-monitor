from openpyxl import load_workbook

from src.report import build_reports


def test_report_files_are_created(tmp_path, monkeypatch):
    import src.report as report

    monkeypatch.setattr(report, "OUTPUT_DIR", tmp_path)
    monkeypatch.setattr(report, "CSV_PATH", tmp_path / "products.csv")
    monkeypatch.setattr(report, "EXCEL_PATH", tmp_path / "report.xlsx")

    products = [
        {"name": "Item A", "url": "https://example.com/a", "price": 20.0},
        {"name": "Item B", "url": "https://example.com/b", "price": 30.0},
    ]

    csv_path, excel_path = build_reports(products, [])

    assert csv_path.exists()
    assert excel_path.exists()

    workbook = load_workbook(excel_path)
    assert "Summary" in workbook.sheetnames
    assert "Products" in workbook.sheetnames
    assert "Price Changes" in workbook.sheetnames
