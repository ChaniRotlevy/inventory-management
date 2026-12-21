"""All SQL lives here. No business rules - only reading and writing rows.

Every function receives an open connection (`conn`) so that a service can
run several queries inside ONE transaction.
"""
import sqlite3
from typing import Optional

from models.customer import Customer
from models.inventory_transaction import InventoryTransaction
from models.order import Order, OrderStatus
from models.order_item import OrderItem
from models.product import Product
from utils.exceptions import DuplicateEmailError, DuplicateProductError
# ===================== PRODUCTS =====================

PRODUCT_SORT_COLUMNS = {"price": "price", "quantity": "quantity", "name": "name"}


def insert_product(conn: sqlite3.Connection, product: Product) -> int:
    try:
        cur = conn.execute(
            "INSERT INTO products (id, name, description, category, price, quantity, "
            "minimum_stock, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (product.id, product.name, product.description, product.category,
             product.price, product.quantity, product.minimum_stock, product.created_at),
        )
    except sqlite3.IntegrityError:
        raise DuplicateProductError(product.id)
    return cur.lastrowid


def get_product_by_id(conn: sqlite3.Connection, product_id: int) -> Optional[Product]:
    row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    return Product.from_row(row) if row else None


def get_all_products(conn: sqlite3.Connection) -> list[Product]:
    rows = conn.execute("SELECT * FROM products ORDER BY id").fetchall()
    return [Product.from_row(r) for r in rows]
def search_products(
    conn: sqlite3.Connection,
    name: Optional[str] = None,
    category: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    sort_by: Optional[str] = None,
    descending: bool = False,
) -> list[Product]:
    conditions: list[str] = []
    params: list = []
    if name:
        conditions.append("name LIKE ?")
        params.append(f"%{name}%")
    if category:
        conditions.append("category = ?")
        params.append(category)
    if min_price is not None:
        conditions.append("price >= ?")
        params.append(min_price)
    if max_price is not None:
        conditions.append("price <= ?")
        params.append(max_price)

    sql = "SELECT * FROM products"
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    column = PRODUCT_SORT_COLUMNS.get(sort_by or "", "id")  # whitelist, never user text
    sql += f" ORDER BY {column} {'DESC' if descending else 'ASC'}"
    return [Product.from_row(r) for r in conn.execute(sql, params).fetchall()]
def update_product(conn: sqlite3.Connection, product: Product) -> None:
    conn.execute(
        "UPDATE products SET name = ?, description = ?, category = ?, price = ?, "
        "quantity = ?, minimum_stock = ? WHERE id = ?",
        (product.name, product.description, product.category, product.price,
         product.quantity, product.minimum_stock, product.id),
    )


def change_product_quantity(conn: sqlite3.Connection, product_id: int, delta: int) -> None:
    """Add (positive) or subtract (negative) stock. CHECK(quantity >= 0) protects us."""
    conn.execute("UPDATE products SET quantity = quantity + ? WHERE id = ?", (delta, product_id))


def delete_product(conn: sqlite3.Connection, product_id: int) -> bool:
    conn.execute("DELETE FROM inventory_transactions WHERE product_id = ?", (product_id,))
    cur = conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    return cur.rowcount > 0
def get_low_stock_products(conn: sqlite3.Connection) -> list[Product]:
    rows = conn.execute(
        "SELECT * FROM products WHERE quantity < minimum_stock ORDER BY quantity"
    ).fetchall()
    return [Product.from_row(r) for r in rows]


def get_out_of_stock_products(conn: sqlite3.Connection) -> list[Product]:
    rows = conn.execute("SELECT * FROM products WHERE quantity = 0 ORDER BY id").fetchall()
    return [Product.from_row(r) for r in rows]


def product_in_orders(conn: sqlite3.Connection, product_id: int) -> bool:
    row = conn.execute(
        "SELECT 1 FROM order_items WHERE product_id = ? LIMIT 1", (product_id,)
    ).fetchone()
    return row is not None
# ===================== CUSTOMERS =====================

def insert_customer(conn: sqlite3.Connection, customer: Customer) -> int:
    try:
        cur = conn.execute(
            "INSERT INTO customers (full_name, email, phone, created_at) VALUES (?, ?, ?, ?)",
            (customer.full_name, customer.email, customer.phone, customer.created_at),
        )
    except sqlite3.IntegrityError:
        raise DuplicateEmailError(customer.email)
    return cur.lastrowid

def get_customer_by_id(conn: sqlite3.Connection, customer_id: int) -> Optional[Customer]:
    row = conn.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
    return Customer.from_row(row) if row else None


def get_customer_by_email(conn: sqlite3.Connection, email: str) -> Optional[Customer]:
    row = conn.execute("SELECT * FROM customers WHERE email = ?", (email,)).fetchone()
    return Customer.from_row(row) if row else None


def get_all_customers(conn: sqlite3.Connection) -> list[Customer]:
    rows = conn.execute("SELECT * FROM customers ORDER BY id").fetchall()
    return [Customer.from_row(r) for r in rows]


def search_customers_by_name(conn: sqlite3.Connection, name: str) -> list[Customer]:
    rows = conn.execute(
        "SELECT * FROM customers WHERE full_name LIKE ? ORDER BY full_name", (f"%{name}%",)
    ).fetchall()
    return [Customer.from_row(r) for r in rows]
def update_customer(conn: sqlite3.Connection, customer: Customer) -> None:
    try:
        conn.execute(
            "UPDATE customers SET full_name = ?, email = ?, phone = ? WHERE id = ?",
            (customer.full_name, customer.email, customer.phone, customer.id),
        )
    except sqlite3.IntegrityError:
        raise DuplicateEmailError(customer.email)


def delete_customer(conn: sqlite3.Connection, customer_id: int) -> bool:
    cur = conn.execute("DELETE FROM customers WHERE id = ?", (customer_id,))
    return cur.rowcount > 0


def customer_has_orders(conn: sqlite3.Connection, customer_id: int) -> bool:
    row = conn.execute(
        "SELECT 1 FROM orders WHERE customer_id = ? LIMIT 1", (customer_id,)
    ).fetchone()
    return row is not None
# ===================== ORDERS =====================

def insert_order(conn: sqlite3.Connection, order: Order) -> int:
    """Insert the order row and all its items. Call inside a transaction."""
    cur = conn.execute(
        "INSERT INTO orders (customer_id, total_price, status, created_at) VALUES (?, ?, ?, ?)",
        (order.customer_id, order.total_price, order.status.value, order.created_at),
    )
    order_id = cur.lastrowid
    conn.executemany(
        "INSERT INTO order_items (order_id, product_id, product_name, quantity, "
        "unit_price, subtotal) VALUES (?, ?, ?, ?, ?, ?)",
        [(order_id, i.product_id, i.product_name, i.quantity, i.unit_price, i.subtotal)
         for i in order.items],
    )
    return order_id
def _load_items(conn: sqlite3.Connection, order_id: int) -> list[OrderItem]:
    rows = conn.execute(
        "SELECT * FROM order_items WHERE order_id = ? ORDER BY id", (order_id,)
    ).fetchall()
    return [OrderItem.from_row(r) for r in rows]


def _rows_to_orders(conn: sqlite3.Connection, rows: list[sqlite3.Row]) -> list[Order]:
    return [Order.from_row(r, _load_items(conn, r["id"])) for r in rows]
def get_order_by_id(conn: sqlite3.Connection, order_id: int) -> Optional[Order]:
    row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    return Order.from_row(row, _load_items(conn, order_id)) if row else None


def get_all_orders(conn: sqlite3.Connection) -> list[Order]:
    rows = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    return _rows_to_orders(conn, rows)


def get_orders_by_customer(conn: sqlite3.Connection, customer_id: int) -> list[Order]:
    rows = conn.execute(
        "SELECT * FROM orders WHERE customer_id = ? ORDER BY id DESC", (customer_id,)
    ).fetchall()
    return _rows_to_orders(conn, rows)


def get_orders_by_status(conn: sqlite3.Connection, status: OrderStatus) -> list[Order]:
    rows = conn.execute(
        "SELECT * FROM orders WHERE status = ? ORDER BY id DESC", (status.value,)
    ).fetchall()
    return _rows_to_orders(conn, rows)


def get_orders_by_date(conn: sqlite3.Connection, start: str, end: str) -> list[Order]:
    """start / end are 'YYYY-MM-DD' (inclusive)."""
    rows = conn.execute(
        "SELECT * FROM orders WHERE date(created_at) BETWEEN ? AND ? ORDER BY created_at",
        (start, end),
    ).fetchall()
    return _rows_to_orders(conn, rows)


def update_order_status(conn: sqlite3.Connection, order_id: int, status: OrderStatus) -> None:
    conn.execute("UPDATE orders SET status = ? WHERE id = ?", (status.value, order_id))
def get_orders_with_customer_names(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """JOIN example: orders together with the customer's name (used for exports)."""
    return conn.execute(
        "SELECT o.id, c.full_name, c.email, o.total_price, o.status, o.created_at "
        "FROM orders o JOIN customers c ON c.id = o.customer_id "
        "ORDER BY o.id"
    ).fetchall()


def get_sales_rows(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """JOIN example for reports: one row per sold item (cancelled orders excluded)."""
    return conn.execute(
        "SELECT o.id AS order_id, o.created_at, o.status, "
        "oi.product_id, oi.product_name, p.category, "
        "oi.quantity, oi.unit_price, oi.subtotal "
        "FROM order_items oi "
        "JOIN orders o ON o.id = oi.order_id "
        "LEFT JOIN products p ON p.id = oi.product_id "
        "WHERE o.status != 'CANCELLED' "
        "ORDER BY o.created_at"
    ).fetchall()
# ===================== INVENTORY TRANSACTIONS =====================

def insert_inventory_transaction(conn: sqlite3.Connection, t: InventoryTransaction) -> int:
    cur = conn.execute(
        "INSERT INTO inventory_transactions (product_id, transaction_type, quantity, "
        "created_at, description) VALUES (?, ?, ?, ?, ?)",
        (t.product_id, t.transaction_type.value, t.quantity, t.created_at, t.description),
    )
    return cur.lastrowid


def get_inventory_transactions(
    conn: sqlite3.Connection, product_id: Optional[int] = None
) -> list[InventoryTransaction]:
    if product_id is None:
        rows = conn.execute(
            "SELECT * FROM inventory_transactions ORDER BY id DESC"
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM inventory_transactions WHERE product_id = ? ORDER BY id DESC",
            (product_id,),
        ).fetchall()
    return [InventoryTransaction.from_row(r) for r in rows]