from pathlib import Path
from typing import Optional

from database import queries as q
from database.connection import DB_PATH, transaction
from models.customer import Customer
from models.order import Order
from utils.exceptions import CustomerHasOrdersError, CustomerNotFoundError
from utils.logger import get_logger

logger = get_logger(__name__)


class CustomerService:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self._db_path = db_path

    def add_customer(self, full_name: str, email: str, phone: str = "") -> Customer:
        customer = Customer(full_name=full_name, email=email, phone=phone)  # validates
        with transaction(self._db_path) as conn:
            customer.id = q.insert_customer(conn, customer)
        logger.info("Customer created: id=%s", customer.id)
        return customer

    def get_customer(self, customer_id: int) -> Customer:
        with transaction(self._db_path) as conn:
            customer = q.get_customer_by_id(conn, customer_id)
        if customer is None:
            raise CustomerNotFoundError(customer_id)
        return customer

    def get_all_customers(self) -> list[Customer]:
        with transaction(self._db_path) as conn:
            return q.get_all_customers(conn)
    def update_customer(
        self,
        customer_id: int,
        full_name: Optional[str] = None,
        email: Optional[str] = None,
        phone: Optional[str] = None,
    ) -> Customer:
        with transaction(self._db_path) as conn:
            customer = q.get_customer_by_id(conn, customer_id)
            if customer is None:
                raise CustomerNotFoundError(customer_id)
            if full_name is not None:
                customer.full_name = full_name
            if email is not None:
                customer.email = email
            if phone is not None:
                customer.phone = phone
            q.update_customer(conn, customer)
        logger.info("Customer updated: id=%s", customer_id)
        return customer

    def delete_customer(self, customer_id: int) -> None:
        with transaction(self._db_path) as conn:
            if q.get_customer_by_id(conn, customer_id) is None:
                raise CustomerNotFoundError(customer_id)
            if q.customer_has_orders(conn, customer_id):
                raise CustomerHasOrdersError(customer_id)
            q.delete_customer(conn, customer_id)
        logger.info("Customer deleted: id=%s", customer_id)

    def search_by_name(self, name: str) -> list[Customer]:
        with transaction(self._db_path) as conn:
            return q.search_customers_by_name(conn, name)

    def get_customer_orders(self, customer_id: int) -> list[Order]:
        with transaction(self._db_path) as conn:
            if q.get_customer_by_id(conn, customer_id) is None:
                raise CustomerNotFoundError(customer_id)
            return q.get_orders_by_customer(conn, customer_id)