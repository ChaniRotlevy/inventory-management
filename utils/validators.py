"""Reusable validation helpers."""
import re

from utils.exceptions import ValidationError

EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def validate_email(email: str) -> str:
    email = email.strip().lower()
    if not EMAIL_PATTERN.fullmatch(email):
        raise ValidationError(f"Invalid email address: {email!r}")
    return email


def validate_non_negative(value: float, field: str) -> float:
    if value < 0:
        raise ValidationError(f"{field} cannot be negative (got {value})")
    return value


def validate_positive_int(value: int, field: str) -> int:
    if not isinstance(value, int) or value <= 0:
        raise ValidationError(f"{field} must be a positive integer (got {value})")
    return value


def validate_non_empty(value: str, field: str) -> str:
    value = value.strip()
    if not value:
        raise ValidationError(f"{field} cannot be empty")
    return value
