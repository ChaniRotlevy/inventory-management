from __future__ import annotations

import sqlite3
from datetime import datetime
from enum import Enum
from typing import Iterator, Optional

from models.order_item import OrderItem
from utils.exceptions import InvalidOrderStatusError, ValidationError


class OrderStatus(str, Enum):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    SHIPPED = "SHIPPED"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


# Single source of truth for allowed status changes.
# Decision: an order can be cancelled only before it ships
# (PENDING / CONFIRMED), because shipped goods cannot be returned to stock
# automatically. DELIVERED and CANCELLED are final.
ALLOWED_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.PENDING: {OrderStatus.CONFIRMED, OrderStatus.CANCELLED},
    OrderStatus.CONFIRMED: {OrderStatus.SHIPPED, OrderStatus.CANCELLED},
    OrderStatus.SHIPPED: {OrderStatus.DELIVERED},
    OrderStatus.DELIVERED: set(),
    OrderStatus.CANCELLED: set(),
}


class Order:
    def __init__(
        self,
        customer_id: int,
        items: Optional[list[OrderItem]] = None,
        status: OrderStatus = OrderStatus.PENDING,
        id: Optional[int] = None,
        created_at: Optional[str] = None,
    ) -> None:
        self.id = id
        self.customer_id = customer_id
        self._items: list[OrderItem] = list(items) if items else []
        self.status = status
        self.created_at = created_at or datetime.now().isoformat(timespec="seconds")

    # --- Items ---
    @property
    def items(self) -> list[OrderItem]:
        return list(self._items)  # copy, so the list cannot be changed from outside

    def add_item(self, item: OrderItem) -> None:
        """Add an item; if the product is already there, merge the quantities."""
        for existing in self._items:
            if existing.product_id == item.product_id:
                existing.quantity += item.quantity
                return
        self._items.append(item)

    @property
    def total_price(self) -> float:
        """Always calculated on the server from the items."""
        return round(sum(item.subtotal for item in self._items), 2)

    # --- Status ---
    def can_transition_to(self, new_status: OrderStatus) -> bool:
        return new_status in ALLOWED_TRANSITIONS[self.status]

    def change_status(self, new_status: OrderStatus) -> None:
        if not self.can_transition_to(new_status):
            raise InvalidOrderStatusError(self.status.value, new_status.value)
        self.status = new_status

    def validate(self) -> None:
        if not self._items:
            raise ValidationError("An order must contain at least one item")

    # --- Conversion ---
    @classmethod
    def from_row(cls, row: sqlite3.Row, items: Optional[list[OrderItem]] = None) -> Order:
        return cls(
            id=row["id"],
            customer_id=row["customer_id"],
            items=items,
            status=OrderStatus(row["status"]),
            created_at=row["created_at"],
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "customer_id": self.customer_id,
            "items": [item.to_dict() for item in self._items],
            "total_price": self.total_price,
            "status": self.status.value,
            "created_at": self.created_at,
        }

    # --- Magic methods ---
    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self) -> Iterator[OrderItem]:
        return iter(self._items)

    def __str__(self) -> str:
        return f"Order #{self.id} [{self.status.value}] total={self.total_price:.2f}"

    def __repr__(self) -> str:
        return f"Order(id={self.id!r}, customer_id={self.customer_id}, items={len(self)})"
