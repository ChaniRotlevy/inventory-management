"""Custom exceptions for the inventory system.

Every exception inherits from InventoryError so main.py can catch them
in one place and translate them to HTTP status codes.
"""


class InventoryError(Exception):
    """Base class for all application errors."""


# --- Not found (404) ---
class ProductNotFoundError(InventoryError):
    def __init__(self, product_id: int) -> None:
        super().__init__(f"Product {product_id} not found")
        self.product_id = product_id


class CustomerNotFoundError(InventoryError):
    def __init__(self, customer_id: int) -> None:
        super().__init__(f"Customer {customer_id} not found")
        self.customer_id = customer_id


class OrderNotFoundError(InventoryError):
    def __init__(self, order_id: int) -> None:
        super().__init__(f"Order {order_id} not found")
        self.order_id = order_id


# --- Bad request (400) ---
class InsufficientStockError(InventoryError):
    def __init__(self, product_id: int, requested: int, available: int) -> None:
        super().__init__(
            f"Insufficient stock for product {product_id}: "
            f"requested {requested}, available {available}"
        )
        self.product_id = product_id
        self.requested = requested
        self.available = available


class ValidationError(InventoryError):
    """Invalid data (negative price, bad email, empty order...)."""


# --- Conflict (409) ---
class InvalidOrderStatusError(InventoryError):
    def __init__(self, current: str, new: str) -> None:
        super().__init__(f"Cannot change order status from {current} to {new}")
        self.current = current
        self.new = new


class DuplicateEmailError(InventoryError):
    def __init__(self, email: str) -> None:
        super().__init__(f"Email {email} is already registered")
        self.email = email


class DuplicateProductError(InventoryError):
    def __init__(self, product_id: int) -> None:
        super().__init__(f"Product {product_id} already exists")
        self.product_id = product_id


class ProductInUseError(InventoryError):
    def __init__(self, product_id: int) -> None:
        super().__init__(f"Product {product_id} appears in orders and cannot be deleted")
        self.product_id = product_id


class CustomerHasOrdersError(InventoryError):
    def __init__(self, customer_id: int) -> None:
        super().__init__(f"Customer {customer_id} has orders and cannot be deleted")
        self.customer_id = customer_id

# --- Data / files ---
class NoDataError(InventoryError):
    """There is nothing to analyze or export yet (404)."""


class ImportFileError(InventoryError):
    """Missing file, wrong extension, empty file or wrong format (400)."""

# Mapping used by the FastAPI exception handler (stage 5)
HTTP_STATUS_BY_ERROR: dict[type[InventoryError], int] = {
    ProductNotFoundError: 404,
    CustomerNotFoundError: 404,
    OrderNotFoundError: 404,
    InsufficientStockError: 400,
    ValidationError: 400,
    InvalidOrderStatusError: 409,
    DuplicateEmailError: 409,
    DuplicateProductError: 409,
    ProductInUseError: 409,
    CustomerHasOrdersError: 409,
    NoDataError: 404,
    ImportFileError: 400,
}
