import sqlite3
from pathlib import Path
from typing import Optional

from database import queries as q
from database.connection import DB_PATH, transaction
from models.inventory_transaction import InventoryTransaction, TransactionType
from models.product import Product
from utils.exceptions import InsufficientStockError, ProductNotFoundError
from utils.logger import get_logger
from utils.validators import validate_positive_int

logger = get_logger(__name__)

# Transaction types that reduce the stock
DECREASING_TYPES = {TransactionType.STOCK_OUT, TransactionType.ORDER}


class InventoryManager:
    """The ONLY place that changes product quantities.

    Every change updates the product AND writes a record in the history.
    """

    def __init__(self, db_path: Path = DB_PATH) -> None:
        self._db_path = db_path

    def apply_change(
        self,
        conn: sqlite3.Connection,
        product_id: int,
        transaction_type: TransactionType,
        quantity: int,
        description: str = "",
    ) -> Product:
        """Change the stock inside an existing transaction (conn).

        OrderManager calls this directly so the order and the stock change
        are saved together.
        """
        validate_positive_int(quantity, "Quantity")
        product = q.get_product_by_id(conn, product_id)
        if product is None:
            raise ProductNotFoundError(product_id)

        if transaction_type in DECREASING_TYPES and product.quantity < quantity:
            raise InsufficientStockError(product_id, quantity, product.quantity)

        record = InventoryTransaction(product_id, transaction_type, quantity, description)
        q.change_product_quantity(conn, product_id, record.signed_quantity)
        q.insert_inventory_transaction(conn, record)
        logger.info(
            "Stock change: product=%s type=%s qty=%s", product_id, transaction_type.value, quantity
        )
        return q.get_product_by_id(conn, product_id)
    def add_stock(self, product_id: int, quantity: int, description: str = "Manual stock in") -> Product:
        with transaction(self._db_path) as conn:
            return self.apply_change(conn, product_id, TransactionType.STOCK_IN, quantity, description)

    def remove_stock(self, product_id: int, quantity: int, description: str = "Manual stock out") -> Product:
        with transaction(self._db_path) as conn:
            return self.apply_change(conn, product_id, TransactionType.STOCK_OUT, quantity, description)
    def get_stock_levels(self) -> list[Product]:
        with transaction(self._db_path) as conn:
            return q.get_all_products(conn)

    def get_out_of_stock(self) -> list[Product]:
        with transaction(self._db_path) as conn:
            return q.get_out_of_stock_products(conn)

    def get_low_stock(self) -> list[Product]:
        with transaction(self._db_path) as conn:
            return q.get_low_stock_products(conn)

    def get_history(self, product_id: Optional[int] = None) -> list[InventoryTransaction]:
        with transaction(self._db_path) as conn:
            if product_id is not None and q.get_product_by_id(conn, product_id) is None:
                raise ProductNotFoundError(product_id)
            return q.get_inventory_transactions(conn, product_id)