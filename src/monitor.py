from dataclasses import dataclass
from typing import Any


@dataclass
class PriceChange:
    url: str
    name: str
    old_price: float
    new_price: float

    @property
    def amount(self) -> float:
        return self.new_price - self.old_price

    @property
    def percent(self) -> float:
        if self.old_price == 0:
            return 0.0
        return (self.amount / self.old_price) * 100


def detect_changes(
    previous: dict[str, float],
    current: list[dict[str, Any]],
) -> list[PriceChange]:
    changes: list[PriceChange] = []

    for product in current:
        old_price = previous.get(product["url"])
        if old_price is not None and old_price != product["price"]:
            changes.append(
                PriceChange(
                    url=product["url"],
                    name=product["name"],
                    old_price=old_price,
                    new_price=product["price"],
                )
            )

    return changes
