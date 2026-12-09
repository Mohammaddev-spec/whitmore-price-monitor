import sys
from datetime import datetime, timezone

from .database import initialize, record_run, save_products
from .logger import get_logger
from .notifier import send_price_change_email, send_report_email
from .report import build_reports
from .scraper import Scraper

logger = get_logger()


def run() -> int:
    started_at = datetime.now(timezone.utc).isoformat()
    initialize()

    try:
        scraper = Scraper(logger)
        products = scraper.scrape()

        if not products:
            logger.error("No valid products were collected.")
            record_run(started_at, datetime.now(timezone.utc).isoformat(), 0, 0, 1)
            return 1

        checked_at = datetime.now(timezone.utc).isoformat()
        changes = save_products(products, checked_at)
        csv_path, excel_path = build_reports(products, changes)

        logger.info("Collected %d valid products", len(products))
        logger.info("Detected %d price changes", len(changes))
        logger.info("CSV report: %s", csv_path)
        logger.info("Excel report: %s", excel_path)

        try:
            if changes:
                if send_price_change_email(changes):
                    logger.info("Price change alert email sent.")
                else:
                    logger.warning("Price change alert email was not sent. Check SMTP settings.")
        except Exception:
            logger.exception("Failed to send price change alert email.")

        try:
            if send_report_email(excel_path):
                logger.info("Excel report email sent.")
            else:
                logger.warning("Excel report email was not sent. Check SMTP settings.")
        except Exception:
            logger.exception("Failed to send Excel report email.")

        finished_at = datetime.now(timezone.utc).isoformat()
        record_run(
            started_at,
            finished_at,
            len(products),
            len(changes),
        )
        return 0

    except Exception:
        logger.exception("Pipeline failed.")
        finished_at = datetime.now(timezone.utc).isoformat()
        record_run(started_at, finished_at, 0, 0, 1)
        return 1


if __name__ == "__main__":
    sys.exit(run())
