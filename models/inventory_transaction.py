from __future__ import annotations

import sqlite3
from datetime import datetime
from enum import Enum
from typing import Optional


class TransactionType(str, Enum):
    STOCK_IN = "STOCK_IN"
    STOCK_OUT = "STOCK_OUT"
    ORDER = "ORDER"
    CANCEL_ORDER = "CANCEL_ORDER"


class InventoryTransaction:
    """A record of one stock change.

    quantity is always positive; the type says whether stock went up or down.
    """

    def __init__(
        self,
        product_id: int,
        transaction_type: TransactionType,
        quantity: int,
        description: str = "",
        id: Optional[int] = None,
        created_at: Optional[str] = None,
    ) -> None:
        self.id = id
        self.product_id = product_id
        self.transaction_type = transaction_type
        self.quantity = quantity
        self.description = description
        self.created_at = created_at or datetime.now().isoformat(timespec="seconds")

    @property
    def signed_quantity(self) -> int:
        """+quantity when stock increased, -quantity when it decreased."""
        increases = {TransactionType.STOCK_IN, TransactionType.CANCEL_ORDER}
        return self.quantity if self.transaction_type in increases else -self.quantity

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> InventoryTransaction:
        return cls(
            id=row["id"],
            product_id=row["product_id"],
            transaction_type=TransactionType(row["transaction_type"]),
            quantity=row["quantity"],
            description=row["description"],
            created_at=row["created_at"],
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "product_id": self.product_id,
            "transaction_type": self.transaction_type.value,
            "quantity": self.quantity,
            "description": self.description,
            "created_at": self.created_at,
        }

    def __str__(self) -> str:
        return f"{self.transaction_type.value} product={self.product_id} qty={self.quantity}"

    def __repr__(self) -> str:
        return f"InventoryTransaction(id={self.id!r}, type={self.transaction_type.value})"
