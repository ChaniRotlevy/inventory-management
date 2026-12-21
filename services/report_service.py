from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from database import queries as q
from database.connection import DB_PATH, transaction
from utils.logger import get_logger, timed

logger = get_logger(__name__)


class ReportGenerator:
    """Builds business reports from the database using Pandas and NumPy."""

    def __init__(self, db_path: Path = DB_PATH) -> None:
        self._db_path = db_path

    def _sales_dataframe(self) -> pd.DataFrame:
        """One row per sold item (cancelled orders are not included)."""
        with transaction(self._db_path) as conn:
            rows = q.get_sales_rows(conn)
        df = pd.DataFrame([dict(r) for r in rows])
        if not df.empty:
            df["created_at"] = pd.to_datetime(df["created_at"])
            df["category"] = df["category"].fillna("Unknown")
        return df

    @timed
    def summary(self) -> dict[str, Any]:
        with transaction(self._db_path) as conn:
            orders = q.get_all_orders(conn)
        if not orders:
            return {
                "total_sales": 0.0,
                "total_orders": 0,
                "orders_by_status": {},
                "average_order_value": 0.0,
                "message": "No data to analyze yet",
            }
        by_status = Counter(o.status.value for o in orders)
        return {
            "total_sales": self.total_sales(),
            "total_orders": len(orders),
            "orders_by_status": dict(by_status),
            "average_order_value": self.average_order_value(),
        }
    def total_sales(self) -> float:
        df = self._sales_dataframe()
        return 0.0 if df.empty else round(float(df["subtotal"].sum()), 2)

    def average_order_value(self) -> float:
        """Mean of the order totals, calculated with NumPy."""
        df = self._sales_dataframe()
        if df.empty:
            return 0.0
        order_totals = df.groupby("order_id")["subtotal"].sum().to_numpy()
        return round(float(np.mean(order_totals)), 2)

    def order_statistics(self) -> dict[str, float]:
        """Extra NumPy statistics on the order totals."""
        df = self._sales_dataframe()
        if df.empty:
            return {}
        totals = df.groupby("order_id")["subtotal"].sum().to_numpy()
        return {
            "mean": round(float(np.mean(totals)), 2),
            "median": round(float(np.median(totals)), 2),
            "std": round(float(np.std(totals)), 2),
            "min": round(float(np.min(totals)), 2),
            "max": round(float(np.max(totals)), 2),
        }
    def top_products(self, limit: int = 5) -> list[dict[str, Any]]:
        """Best sellers by units sold (uses Counter)."""
        df = self._sales_dataframe()
        if df.empty:
            return []
        units: Counter[str] = Counter()
        for name, qty in zip(df["product_name"], df["quantity"]):
            units[name] += int(qty)
        return [{"product": n, "units_sold": c} for n, c in units.most_common(limit)]

    def top_revenue_products(self, limit: int = 5) -> list[dict[str, Any]]:
        df = self._sales_dataframe()
        if df.empty:
            return []
        grouped = df.groupby("product_name")["subtotal"].sum().sort_values(ascending=False)
        return [
            {"product": name, "revenue": round(float(rev), 2)}
            for name, rev in grouped.head(limit).items()
        ]
    def monthly_sales(self) -> list[dict[str, Any]]:
        df = self._sales_dataframe()
        if df.empty:
            return []
        df["month"] = df["created_at"].dt.strftime("%Y-%m")
        grouped = df.groupby("month")["subtotal"].sum().sort_index()
        return [{"month": m, "sales": round(float(s), 2)} for m, s in grouped.items()]

    def sales_by_category(self) -> list[dict[str, Any]]:
        df = self._sales_dataframe()
        if df.empty:
            return []
        grouped = df.groupby("category")["subtotal"].sum().sort_values(ascending=False)
        return [{"category": c, "revenue": round(float(r), 2)} for c, r in grouped.items()]

    def low_stock(self) -> list[dict[str, Any]]:
        with transaction(self._db_path) as conn:
            products = q.get_low_stock_products(conn)
        return [p.to_dict() for p in products]