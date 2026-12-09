import logging
import time

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .config import settings
from .logger import get_logger
from .parser import parse_product_page, parse_shop_page

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/154.0.0.0 Safari/537.36"
)


class Scraper:
    def __init__(self, logger: logging.Logger | None = None):
        self.logger = logger or get_logger()
        self.session = self._create_session()

    @staticmethod
    def _create_session() -> requests.Session:
        session = requests.Session()
        session.headers.update(
            {
                "User-Agent": USER_AGENT,
                "Accept-Language": "en-GB,en;q=0.9",
            }
        )

        retry = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET",),
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retry)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        return session

    def close(self) -> None:
        self.session.close()

    def get(self, url: str) -> str | None:
        try:
            response = self.session.get(url, timeout=settings.timeout)
        except requests.RequestException as exc:
            self.logger.warning("Request failed: %s | %s", url, exc)
            return None

        if response.status_code in (403, 429):
            self.logger.warning(
                "Access limited: HTTP %s | %s",
                response.status_code,
                url,
            )
            return None

        if response.status_code >= 400:
            self.logger.warning("HTTP %s | %s", response.status_code, url)
            return None

        return response.text

    def discover_products(self) -> list[dict]:
        self.logger.info("Loading shop page: %s", settings.shop_url)
        html = self.get(settings.shop_url)

        if not html:
            return []

        products = parse_shop_page(html, settings.base_url)
        products = products[: settings.max_products]

        self.logger.info("Discovered %d product links", len(products))
        return products

    def scrape(self) -> list[dict]:
        discovered = self.discover_products()
        results: list[dict] = []

        try:
            for index, item in enumerate(discovered, start=1):
                self.logger.info(
                    "Fetching product %d/%d: %s",
                    index,
                    len(discovered),
                    item["url"],
                )

                html = self.get(item["url"])

                if html:
                    product = parse_product_page(html, item["url"])

                    if product["name"] and product["price"] is not None:
                        results.append(product)
                    else:
                        self.logger.warning(
                            "Validation failed: %s",
                            item["url"],
                        )

                if index < len(discovered):
                    time.sleep(settings.delay)
        finally:
            self.close()

        self.logger.info("Collected %d valid products", len(results))
        return results


WhitmoreScraper = Scraper
