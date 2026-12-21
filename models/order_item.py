from __future__ import annotations

import sqlite3
from typing import Optional

from utils.validators import validate_non_negative, validate_positive_int


class OrderItem:
    """One product line inside an order.

    product_name and unit_price are a snapshot from the time of the order,
    so later price changes do not alter old orders.
    """

    def __init__(
        self,
        product_id: int,
        product_name: str,
        quantity: int,
        unit_price: float,
        id: Optional[int] = None,
        order_id: Optional[int] = None,
    ) -> None:
        self.id = id
        self.order_id = order_id
        self.product_id = product_id
        self.product_name = product_name
        self.quantity = quantity
        self.unit_price = unit_price

    @property
    def quantity(self) -> int:
        return self._quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        self._quantity = validate_positive_int(value, "Order item quantity")

    @property
    def unit_price(self) -> float:
        return self._unit_price

    @unit_price.setter
    def unit_price(self, value: float) -> None:
        self._unit_price = validate_non_negative(value, "Unit price")

    @property
    def subtotal(self) -> float:
        return round(self.quantity * self.unit_price, 2)

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> OrderItem:
        return cls(
            id=row["id"],
            order_id=row["order_id"],
            product_id=row["product_id"],
            product_name=row["product_name"],
            quantity=row["quantity"],
            unit_price=row["unit_price"],
        )

    def to_dict(self) -> dict:
        return {
            "product_id": self.product_id,
            "product_name": self.product_name,
            "quantity": self.quantity,
            "unit_price": self.unit_price,
            "subtotal": self.subtotal,
        }

    def __str__(self) -> str:
        return f"{self.product_name} x{self.quantity} @ {self.unit_price:.2f} = {self.subtotal:.2f}"

    def __repr__(self) -> str:
        return f"OrderItem(product_id={self.product_id}, quantity={self.quantity})"
