from pathlib import Path
from typing import Optional

from database import queries as q
from database.connection import DB_PATH, transaction
from models.inventory_transaction import InventoryTransaction, TransactionType
from models.product import Product
from utils.exceptions import ProductInUseError, ProductNotFoundError, ValidationError
from utils.logger import get_logger

logger = get_logger(__name__)

ALLOWED_SORT_FIELDS = ("price", "quantity", "name")


class ProductService:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self._db_path = db_path

    def add_product(
        self,
        name: str,
        price: float,
        quantity: int = 0,
        minimum_stock: int = 0,
        category: str = "General",
        description: str = "",
        product_id: Optional[int] = None,
    ) -> Product:
        product = Product(
            name=name, price=price, quantity=quantity, minimum_stock=minimum_stock,
            category=category, description=description, id=product_id,
        )  # the model validates the data
        with transaction(self._db_path) as conn:
            product.id = q.insert_product(conn, product)
            if product.quantity > 0:  # keep the history consistent with the quantity
                q.insert_inventory_transaction(
                    conn,
                    InventoryTransaction(
                        product.id, TransactionType.STOCK_IN, product.quantity, "Initial stock"
                    ),
                )
        logger.info("Product created: id=%s name=%s", product.id, product.name)
        return product

    def get_product(self, product_id: int) -> Product:
        with transaction(self._db_path) as conn:
            product = q.get_product_by_id(conn, product_id)
        if product is None:
            raise ProductNotFoundError(product_id)
        return product

    def get_all_products(self) -> list[Product]:
        with transaction(self._db_path) as conn:
            return q.get_all_products(conn)
    def update_product(
        self,
        product_id: int,
        name: Optional[str] = None,
        description: Optional[str] = None,
        category: Optional[str] = None,
        price: Optional[float] = None,
        minimum_stock: Optional[int] = None,
    ) -> Product:
        """Update product details. Quantity is NOT changed here - use InventoryManager."""
        with transaction(self._db_path) as conn:
            product = q.get_product_by_id(conn, product_id)
            if product is None:
                raise ProductNotFoundError(product_id)
            # assigning goes through the properties, so the validation runs
            if name is not None:
                product.name = name
            if description is not None:
                product.description = description
            if category is not None:
                product.category = category
            if price is not None:
                product.price = price
            if minimum_stock is not None:
                product.minimum_stock = minimum_stock
            q.update_product(conn, product)
        logger.info("Product updated: id=%s", product_id)
        return product

    def delete_product(self, product_id: int) -> None:
        with transaction(self._db_path) as conn:
            if q.get_product_by_id(conn, product_id) is None:
                raise ProductNotFoundError(product_id)
            if q.product_in_orders(conn, product_id):
                raise ProductInUseError(product_id)
            q.delete_product(conn, product_id)
        logger.info("Product deleted: id=%s", product_id)
    def search_products(
        self,
        name: Optional[str] = None,
        category: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        sort_by: Optional[str] = None,
        descending: bool = False,
    ) -> list[Product]:
        if sort_by is not None and sort_by not in ALLOWED_SORT_FIELDS:
            raise ValidationError(f"sort_by must be one of {ALLOWED_SORT_FIELDS}")
        if min_price is not None and max_price is not None and min_price > max_price:
            raise ValidationError("min_price cannot be greater than max_price")
        with transaction(self._db_path) as conn:
            return q.search_products(conn, name, category, min_price, max_price, sort_by, descending)

    def get_low_stock(self) -> list[Product]:
        with transaction(self._db_path) as conn:
            return q.get_low_stock_products(conn)
