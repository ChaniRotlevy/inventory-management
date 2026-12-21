from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Optional

from utils.validators import validate_email, validate_non_empty

class Customer:
    def __init__(
        self,
        full_name: str,
        email: str,
        phone: str = "",
        id: Optional[int] = None,
        created_at: Optional[str] = None,
    ) -> None:
        self.id = id
        self.full_name = full_name
        self.email = email
        self.phone = phone
        self.created_at = created_at or datetime.now().isoformat(timespec="seconds")
    @property
    def full_name(self) -> str:
        return self._full_name

    @full_name.setter
    def full_name(self, value: str) -> None:
        self._full_name = validate_non_empty(value, "Full name")

    @property
    def email(self) -> str:
        return self._email

    @email.setter
    def email(self, value: str) -> None:
        self._email = validate_email(value)

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> Customer:
        return cls(
            id=row["id"],
            full_name=row["full_name"],
            email=row["email"],
            phone=row["phone"],
            created_at=row["created_at"],
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "created_at": self.created_at,
        }

    def __str__(self) -> str:
        return f"{self.full_name} <{self.email}>"

    def __repr__(self) -> str:
        return f"Customer(id={self.id!r}, full_name={self.full_name!r})"
