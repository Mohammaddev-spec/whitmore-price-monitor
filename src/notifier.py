import os
import smtplib
from email.message import EmailMessage
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from .config import BASE_DIR

load_dotenv(BASE_DIR / ".env")


def _smtp_settings():
    host = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT", "587"))
    username = os.getenv("SMTP_USERNAME")
    password = os.getenv("SMTP_PASSWORD")
    recipient = os.getenv("ALERT_EMAIL")
    return host, port, username, password, recipient


def send_report_email(report_path: Path) -> bool:
    host, port, username, password, recipient = _smtp_settings()

    if not all([host, username, password, recipient]) or not report_path.exists():
        return False

    message = EmailMessage()
    message["Subject"] = "Whitmore Trading - Price Report"
    message["From"] = username
    message["To"] = recipient
    message.set_content(
        "The latest Whitmore Trading price monitoring report is attached.\n\n"
        "The Excel file includes the current product data, clickable product links, "
        "price summary, price changes, and a visual price chart."
    )

    with report_path.open("rb") as file:
        message.add_attachment(
            file.read(),
            maintype="application",
            subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=report_path.name,
        )

    with smtplib.SMTP(host, port, timeout=20) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(username, password)
        server.send_message(message)

    return True


def send_price_change_email(changes: list[dict[str, Any]]) -> bool:
    """Send a separate email alert when one or more prices changed."""
    if not changes:
        return False

    host, port, username, password, recipient = _smtp_settings()

    if not all([host, username, password, recipient]):
        return False

    lines = [
        "Whitmore Trading detected the following price changes:",
        "",
    ]

    for change in changes:
        old_price = float(change["old_price"])
        new_price = float(change["new_price"])
        amount = float(change["change"])
        percent = float(change["change_percent"])
        direction = "DECREASE" if amount < 0 else "INCREASE"

        lines.extend(
            [
                f"{direction}: {change['name']}",
                f"Old price: £{old_price:,.2f}",
                f"New price: £{new_price:,.2f}",
                f"Change: £{amount:+,.2f} ({percent:+.2f}%)",
                f"URL: {change['url']}",
                "",
            ]
        )

    lines.append("The full Excel report is also sent separately after each successful run.")

    message = EmailMessage()
    message["Subject"] = f"Whitmore Trading - {len(changes)} Price Change(s) Detected"
    message["From"] = username
    message["To"] = recipient
    message.set_content("\n".join(lines))

    with smtplib.SMTP(host, port, timeout=20) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(username, password)
        server.send_message(message)

    return True
