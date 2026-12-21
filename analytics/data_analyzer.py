from pathlib import Path

import numpy as np
import pandas as pd

from database.connection import DB_PATH
from services.report_service import ReportGenerator
from utils.exceptions import NoDataError


class DataAnalyzer:
    """Turns the report results into Pandas tables, ready for charts and export."""

    def __init__(self, db_path: Path = DB_PATH) -> None:
        self._generator = ReportGenerator(db_path)

    def sales_tables(self) -> dict[str, pd.DataFrame]:
        """The four sales tables. Raises NoDataError when there are no sales yet."""
        tables = {
            "top_products": pd.DataFrame(self._generator.top_products(10)),
            "top_revenue_products": pd.DataFrame(self._generator.top_revenue_products(10)),
            "monthly_sales": self._monthly_with_growth(),
            "sales_by_category": pd.DataFrame(self._generator.sales_by_category()),
        }
        if all(table.empty for table in tables.values()):
            raise NoDataError("There are no sales to analyze yet")
        return tables
    def _monthly_with_growth(self) -> pd.DataFrame:
        """Monthly sales plus the growth (in %) compared to the previous month."""
        df = pd.DataFrame(self._generator.monthly_sales())
        if df.empty:
            return df
        sales = df["sales"].to_numpy(dtype=float)
        growth = np.full(len(sales), np.nan)  # the first month has nothing to compare to
        if len(sales) > 1:
            previous = sales[:-1]
            with np.errstate(divide="ignore", invalid="ignore"):
                growth[1:] = np.where(previous > 0, (sales[1:] - previous) / previous * 100, np.nan)
        df["growth_pct"] = np.round(growth, 2)
        return df