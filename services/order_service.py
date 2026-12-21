from datetime import datetime
from pathlib import Path

from database import queries as q
from database.connection import DB_PATH, transaction
from models.inventory_transaction import TransactionType
from models.order import Order, OrderStatus
from models.order_item import OrderItem
from services.inventory_service import InventoryManager
from utils.exceptions import (
    CustomerNotFoundError,
    OrderNotFoundError,
    ProductNotFoundError,
    ValidationError,
)
from utils.logger import get_logger, timed

logger = get_logger(__name__)


def _validate_date(value: str, field: str) -> str:
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise ValidationError(f"{field} must be in YYYY-MM-DD format (got {value!r})")
    return value


class OrderManager:
    """Order process. Uses InventoryManager (composition) for all stock changes."""

    def __init__(self, db_path: Path = DB_PATH) -> None:
        self._db_path = db_path
        self._inventory = InventoryManager(db_path)

    @timed
    def create_order(self, customer_id: int, items: list[tuple[int, int]]) -> Order:
        """items = list of (product_id, quantity). Everything is ONE transaction."""
        with transaction(self._db_path) as conn:
            if q.get_customer_by_id(conn, customer_id) is None:
                raise CustomerNotFoundError(customer_id)

            order = Order(customer_id)
            for product_id, quantity in items:
                product = q.get_product_by_id(conn, product_id)
                if product is None:
                    raise ProductNotFoundError(product_id)
                # price is taken from the DB, never from the user
                order.add_item(OrderItem(product.id, product.name, quantity, product.price))
            order.validate()  # at least one item

            order.id = q.insert_order(conn, order)
            for item in order.items:
                self._inventory.apply_change(
                    conn, item.product_id, TransactionType.ORDER, item.quantity,
                    f"Order #{order.id}",
                )
        logger.info("Order created: id=%s total=%.2f", order.id, order.total_price)
        return order
    def cancel_order(self, order_id: int) -> Order:
        with transaction(self._db_path) as conn:
            order = q.get_order_by_id(conn, order_id)
            if order is None:
                raise OrderNotFoundError(order_id)
            order.change_status(OrderStatus.CANCELLED)  # raises if not allowed
            q.update_order_status(conn, order_id, order.status)
            for item in order.items:
                self._inventory.apply_change(
                    conn, item.product_id, TransactionType.CANCEL_ORDER, item.quantity,
                    f"Cancel order #{order_id}",
                )
        logger.info("Order cancelled: id=%s", order_id)
        return order

    def update_status(self, order_id: int, new_status: OrderStatus) -> Order:
        if new_status == OrderStatus.CANCELLED:
            return self.cancel_order(order_id)  # cancelling must also return the stock
        with transaction(self._db_path) as conn:
            order = q.get_order_by_id(conn, order_id)
            if order is None:
                raise OrderNotFoundError(order_id)
            order.change_status(new_status)  # raises if not allowed
            q.update_order_status(conn, order_id, order.status)
        logger.info("Order %s status -> %s", order_id, new_status.value)
        return order
    def get_order(self, order_id: int) -> Order:
        with transaction(self._db_path) as conn:
            order = q.get_order_by_id(conn, order_id)
        if order is None:
            raise OrderNotFoundError(order_id)
        return order

    def get_all_orders(self) -> list[Order]:
        with transaction(self._db_path) as conn:
            return q.get_all_orders(conn)

    def get_orders_by_customer(self, customer_id: int) -> list[Order]:
        with transaction(self._db_path) as conn:
            if q.get_customer_by_id(conn, customer_id) is None:
                raise CustomerNotFoundError(customer_id)
            return q.get_orders_by_customer(conn, customer_id)

    def get_orders_by_status(self, status: OrderStatus) -> list[Order]:
        with transaction(self._db_path) as conn:
            return q.get_orders_by_status(conn, status)

    def get_orders_by_date(self, start: str, end: str) -> list[Order]:
        _validate_date(start, "start")
        _validate_date(end, "end")
        if start > end:
            raise ValidationError("start date cannot be after end date")
        with transaction(self._db_path) as conn:
            return q.get_orders_by_date(conn, start, end)