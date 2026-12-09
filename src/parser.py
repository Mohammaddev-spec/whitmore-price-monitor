import re
from urllib.parse import urljoin, urlsplit, urlunsplit

from bs4 import BeautifulSoup

PRICE_PATTERN = re.compile(r"£\s*([0-9]+(?:,[0-9]{3})*(?:\.\d{1,2})?)")
OPTION_PATTERN = re.compile(r"^(Style|Color|Size)\*?$", re.IGNORECASE)


def clean_text(value: str | None) -> str | None:
    if not value:
        return None
    return re.sub(r"\s+", " ", value).strip()


def parse_price(value: str | None) -> float | None:
    """Extract a GBP price from text without treating product years as prices."""
    if not value:
        return None

    match = PRICE_PATTERN.search(value)
    if not match:
        return None

    return float(match.group(1).replace(",", ""))


def normalize_url(base_url: str, href: str) -> str:
    url = urljoin(base_url, href)
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, parts.path.rstrip("/"), "", ""))


def parse_shop_page(html: str, base_url: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    products: list[dict] = []
    seen_urls: set[str] = set()

    for link in soup.select('a[href*="/product-page/"]'):
        href = link.get("href")
        if not href:
            continue

        url = normalize_url(base_url, href)
        if url in seen_urls:
            continue

        name = clean_text(link.get_text(" ", strip=True))
        if name:
            name = clean_text(PRICE_PATTERN.sub("", name).strip(" -|"))
        if not name or name.lower() in {"add to cart", "buy now"}:
            continue

        price = parse_price(clean_text(link.get_text(" ", strip=True)))
        container = link

        for _ in range(6):
            if container.parent is None:
                break
            container = container.parent
            product_links = container.select('a[href*="/product-page/"]')
            if len(product_links) == 1:
                price = price or parse_price(clean_text(container.get_text(" ", strip=True)))
                if price is not None:
                    break

        products.append({"name": name, "price": price, "url": url})
        seen_urls.add(url)

    return products


def _find_product_price(soup: BeautifulSoup) -> float | None:
    for node in soup.find_all(string=PRICE_PATTERN):
        price = parse_price(str(node))
        if price is not None:
            return price

    return parse_price(soup.get_text(" ", strip=True))


def _find_meta_content(soup: BeautifulSoup, property_name: str) -> str | None:
    node = soup.find("meta", attrs={"property": property_name})
    return clean_text(node.get("content")) if node else None


def _find_option_labels(soup: BeautifulSoup) -> str | None:
    labels: list[str] = []

    for node in soup.find_all(string=OPTION_PATTERN):
        label = clean_text(str(node)).replace("*", "")
        if label and label not in labels:
            labels.append(label)

    return ", ".join(labels) if labels else None


def parse_product_page(html: str, url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")

    title_node = soup.find("h1")
    name = clean_text(title_node.get_text(" ", strip=True)) if title_node else None
    name = name or _find_meta_content(soup, "og:title")

    return {
        "name": name,
        "price": _find_product_price(soup),
        "url": url,
        "image_url": _find_meta_content(soup, "og:image"),
        "description": _find_meta_content(soup, "og:description"),
        "options": _find_option_labels(soup),
    }
