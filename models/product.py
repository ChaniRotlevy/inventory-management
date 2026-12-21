from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Optional

from utils.validators import validate_non_empty, validate_non_negative


class Product:
    def __init__(
        self,
        name: str,
        price: float,
        quantity: int = 0,
        minimum_stock: int = 0,
        category: str = "General",
        description: str = "",
        id: Optional[int] = None,
        created_at: Optional[str] = None,
    ) -> None:
        self.id = id
        self.name = name
        self.description = description
        self.category = category
        self.price = price
        self.quantity = quantity
        self.minimum_stock = minimum_stock
        self.created_at = created_at or datetime.now().isoformat(timespec="seconds")

    # --- Properties with validation (encapsulation) ---
    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        self._name = validate_non_empty(value, "Product name")

    @property
    def price(self) -> float:
        return self._price

    @price.setter
    def price(self, value: float) -> None:
        self._price = validate_non_negative(value, "Price")

    @property
    def quantity(self) -> int:
        return self._quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        self._quantity = int(validate_non_negative(value, "Quantity"))

    @property
    def minimum_stock(self) -> int:
        return self._minimum_stock

    @minimum_stock.setter
    def minimum_stock(self, value: int) -> None:
        self._minimum_stock = int(validate_non_negative(value, "Minimum stock"))

    # --- Behaviour ---
    def is_low_stock(self) -> bool:
        return self.quantity < self.minimum_stock

    def is_out_of_stock(self) -> bool:
        return self.quantity == 0

    # --- Conversion ---
    @classmethod
    def from_row(cls, row: sqlite3.Row) -> Product:
        return cls(
            id=row["id"],
            name=row["name"],
            description=row["description"],
            category=row["category"],
            price=row["price"],
            quantity=row["quantity"],
            minimum_stock=row["minimum_stock"],
            created_at=row["created_at"],
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "price": self.price,
            "quantity": self.quantity,
            "minimum_stock": self.minimum_stock,
            "created_at": self.created_at,
        }

    # --- Magic methods ---
    def __str__(self) -> str:
        return f"{self.name} ({self.category}) - {self.price:.2f} x {self.quantity}"

    def __repr__(self) -> str:
        return f"Product(id={self.id!r}, name={self.name!r}, price={self.price})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Product) and self.id is not None and self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)
