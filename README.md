# E-commerce Price Monitor

An end-to-end Python application for collecting product data from a live e-commerce website, storing price history, detecting price changes, and generating CSV and Excel reports.

## What it does

- Discovers product pages from the store
- Extracts product information and prices
- Stores products and price history in SQLite
- Detects price changes between runs
- Generates CSV and formatted Excel reports
- Keeps run history and application logs
- Supports optional email alerts for price changes
- Uses retries, timeouts, request delays, and HTTP error handling

## Stack

Python, Requests, BeautifulSoup, Pandas, OpenPyXL, SQLite, Pytest

## Run

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python -m src.main
```

Reports are written to `output/`.

## Email alerts

Email alerts are optional. Add the SMTP settings to `.env` only if alerts are needed.

## Notes

The scraper uses normal HTTP requests and does not attempt to bypass CAPTCHAs or access controls. Live website markup can change, so selectors may need maintenance over time.

## Portfolio Demo: Fake Price Change

To create a realistic price-change example without changing the live website:

1. Run the monitor once so `data/products.db` contains current prices.
2. Run:
   `python demo_fake_price_change.py`
3. Run the monitor again:
   `python -m src.main`

The next Excel report will show `previous_price`, `price_change`, `change_percent`, and `change_status` in the **Products** sheet, and the **Price Changes** sheet will contain the detected change. The price-change alert email will also be triggered.

The demo changes only the local SQLite database and is intended for portfolio screenshots/testing.
