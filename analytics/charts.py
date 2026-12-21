from pathlib import Path

import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

from analytics.data_analyzer import DataAnalyzer
from utils.exceptions import NoDataError
from utils.logger import get_logger

logger = get_logger(__name__)

CHARTS_DIR = Path(__file__).resolve().parent.parent / "exports" / "charts"


def _save(fig: Figure, file_name: str, charts_dir: Path) -> Path:
    charts_dir.mkdir(parents=True, exist_ok=True)
    path = charts_dir / file_name
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    logger.info("Chart saved: %s", path)
    return path


def _require(table: pd.DataFrame, name: str) -> pd.DataFrame:
    if table.empty:
        raise NoDataError(f"No data for the {name} chart")
    return table
def top_products_chart(tables: dict[str, pd.DataFrame], charts_dir: Path = CHARTS_DIR) -> Path:
    """Bar chart: the best selling products (units sold)."""
    df = _require(tables["top_products"], "top products")
    fig = Figure(figsize=(8, 5))
    ax = fig.subplots()
    bars = ax.bar(df["product"], df["units_sold"], color="#4C78A8")
    ax.bar_label(bars)
    ax.set_title("Top Selling Products")
    ax.set_xlabel("Product")
    ax.set_ylabel("Units sold")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))  # whole numbers only
    ax.tick_params(axis="x", rotation=30)
    return _save(fig, "top_products.png", charts_dir)


def monthly_sales_chart(tables: dict[str, pd.DataFrame], charts_dir: Path = CHARTS_DIR) -> Path:
    """Line chart: total sales for each month."""
    df = _require(tables["monthly_sales"], "monthly sales")
    fig = Figure(figsize=(8, 5))
    ax = fig.subplots()
    ax.plot(df["month"], df["sales"], marker="o", color="#F58518")
    ax.set_title("Sales by Month")
    ax.set_xlabel("Month")
    ax.set_ylabel("Sales")
    ax.grid(True, alpha=0.3)
    return _save(fig, "monthly_sales.png", charts_dir)
def category_chart(tables: dict[str, pd.DataFrame], charts_dir: Path = CHARTS_DIR) -> Path:
    """Pie chart: how the sales are divided between categories."""
    df = _require(tables["sales_by_category"], "categories")
    fig = Figure(figsize=(7, 7))
    ax = fig.subplots()
    ax.pie(df["revenue"], labels=df["category"], autopct="%1.1f%%", startangle=90)
    ax.set_title("Sales Distribution by Category")
    return _save(fig, "sales_by_category.png", charts_dir)


def generate_all_charts(analyzer: DataAnalyzer | None = None, charts_dir: Path = CHARTS_DIR) -> list[Path]:
    """Create the three charts. Raises NoDataError when there are no sales yet."""
    analyzer = analyzer or DataAnalyzer()
    tables = analyzer.sales_tables()  # one query for all three charts
    return [
        top_products_chart(tables, charts_dir),
        monthly_sales_chart(tables, charts_dir),
        category_chart(tables, charts_dir),
    ]