from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    base_url: str = os.getenv("BASE_URL", "https://www.whitmoretrading.co.uk")
    shop_url: str = os.getenv("SHOP_URL", "https://www.whitmoretrading.co.uk")
    timeout: int = int(os.getenv("REQUEST_TIMEOUT", "20"))
    delay: float = float(os.getenv("REQUEST_DELAY", "1.0"))
    max_products: int = int(os.getenv("MAX_PRODUCTS", "50"))


settings = Settings()
