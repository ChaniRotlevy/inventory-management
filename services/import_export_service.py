import csv
import json
from pathlib import Path
from typing import Any, Optional

import pandas as pd

from analytics.data_analyzer import DataAnalyzer
from database import queries as q
from database.connection import DB_PATH, transaction
from services.customer_service import CustomerService
from services.product_service import ProductService
from utils.exceptions import ImportFileError, InventoryError, NoDataError, ValidationError
from utils.logger import get_logger

logger = get_logger(__name__)

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
EXPORTS_DIR = PROJECT_DIR / "exports"


def _to_float(value: Any, field: str) -> float:
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        raise ValidationError(f"{field} must be a number (got {value!r})")


def _to_int(value: Any, field: str, default: int = 0) -> int:
    if value is None or str(value).strip() == "":
        return default
    try:
        return int(str(value).strip())
    except ValueError:
        raise ValidationError(f"{field} must be a whole number (got {value!r})")
class ImportExportService:
    def __init__(
        self,
        db_path: Path = DB_PATH,
        data_dir: Path = DATA_DIR,
        exports_dir: Path = EXPORTS_DIR,
    ) -> None:
        self._db_path = db_path
        self._data_dir = data_dir
        self._exports_dir = exports_dir
        self._products = ProductService(db_path)
        self._customers = CustomerService(db_path)

    # ------------------------------------------------------------ helpers
    def _data_file(self, file_name: str, suffix: str) -> Path:
        """Find a file inside the data folder and check it is usable."""
        path = self._data_dir / Path(file_name).name  # .name drops any folders (safety)
        if path.suffix.lower() != suffix:
            raise ImportFileError(f"The file must be a {suffix} file (got {path.name!r})")
        if not path.is_file():
            raise ImportFileError(f"File not found: data/{path.name}")
        return path

    def _export_path(self, file_name: str) -> Path:
        self._exports_dir.mkdir(parents=True, exist_ok=True)
        return self._exports_dir / file_name
    # ------------------------------------------------------------ import
    def import_products_csv(self, file_name: str = "products.csv") -> dict[str, Any]:
        """Load products from data/<file_name>. Bad rows are reported, not fatal."""
        path = self._data_file(file_name, ".csv")
        try:
            with open(path, newline="", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                columns = {c.strip().lower() for c in (reader.fieldnames or [])}
                if not {"name", "price"} <= columns:
                    raise ImportFileError("CSV must have a header row with at least: name, price")
                rows = [
                    (number, {k.strip().lower(): v for k, v in row.items() if k})
                    for number, row in enumerate(reader, start=2)  # row 1 is the header
                ]
        except UnicodeDecodeError:
            raise ImportFileError("The file is not valid UTF-8 text")
        except csv.Error as e:
            raise ImportFileError(f"Invalid CSV format: {e}")

        if not rows:
            raise ImportFileError("The CSV file has no data rows")

        known_names = {p.name.lower() for p in self._products.get_all_products()}
        imported, errors = 0, []
        for number, row in rows:
            try:
                name = (row.get("name") or "").strip()
                if name.lower() in known_names:
                    raise ValidationError(f"Product {name!r} already exists")
                self._products.add_product(
                    name=name,
                    price=_to_float(row.get("price"), "price"),
                    quantity=_to_int(row.get("quantity"), "quantity"),
                    minimum_stock=_to_int(row.get("minimum_stock"), "minimum_stock"),
                    category=(row.get("category") or "").strip() or "General",
                    description=(row.get("description") or "").strip(),
                )
                known_names.add(name.lower())
                imported += 1
            except InventoryError as e:
                errors.append({"row": number, "error": str(e)})
        logger.info("Products import from %s: %s imported, %s failed", path.name, imported, len(errors))
        return {"file": path.name, "imported": imported, "failed": len(errors), "errors": errors}
    def import_customers_json(self, file_name: str = "customers.json") -> dict[str, Any]:
        """Load customers from data/<file_name> (a JSON list of objects)."""
        path = self._data_file(file_name, ".json")
        try:
            with open(path, encoding="utf-8-sig") as f:
                data = json.load(f)
        except UnicodeDecodeError:
            raise ImportFileError("The file is not valid UTF-8 text")
        except json.JSONDecodeError as e:
            raise ImportFileError(f"Invalid JSON format: {e}")

        if not isinstance(data, list):
            raise ImportFileError("The JSON file must contain a list of customers")
        if not data:
            raise ImportFileError("The JSON file has no customers")

        imported, errors = 0, []
        for number, item in enumerate(data, start=1):
            try:
                if not isinstance(item, dict):
                    raise ValidationError("Each customer must be a JSON object")
                self._customers.add_customer(
                    full_name=str(item.get("full_name") or ""),
                    email=str(item.get("email") or ""),
                    phone=str(item.get("phone") or ""),
                )
                imported += 1
            except InventoryError as e:
                errors.append({"row": number, "error": str(e)})
        logger.info("Customers import from %s: %s imported, %s failed", path.name, imported, len(errors))
        return {"file": path.name, "imported": imported, "failed": len(errors), "errors": errors}
    # ------------------------------------------------------------ export
    def export_products_csv(self, file_name: str = "products_export.csv") -> dict[str, Any]:
        products = self._products.get_all_products()
        if not products:
            raise NoDataError("There are no products to export")
        path = self._export_path(file_name)
        # utf-8-sig so Excel opens Hebrew text correctly
        pd.DataFrame([p.to_dict() for p in products]).to_csv(path, index=False, encoding="utf-8-sig")
        logger.info("Exported %s products to %s", len(products), path)
        return {"file": f"exports/{path.name}", "rows": len(products)}
    def export_orders_excel(self, file_name: str = "orders_export.xlsx") -> dict[str, Any]:
        with transaction(self._db_path) as conn:
            order_rows = [dict(r) for r in q.get_orders_with_customer_names(conn)]  # uses a JOIN
            orders = q.get_all_orders(conn)
        if not order_rows:
            raise NoDataError("There are no orders to export")
        item_rows = [
            {"order_id": order.id, **item.to_dict()} for order in orders for item in order.items
        ]
        path = self._export_path(file_name)
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            pd.DataFrame(order_rows).to_excel(writer, sheet_name="Orders", index=False)
            pd.DataFrame(item_rows).to_excel(writer, sheet_name="Order Items", index=False)
        logger.info("Exported %s orders to %s", len(order_rows), path)
        return {"file": f"exports/{path.name}", "rows": len(order_rows)}
    def export_sales_reports_csv(self, analyzer: Optional[DataAnalyzer] = None) -> dict[str, Any]:
        """One CSV file for each sales report table."""
        analyzer = analyzer or DataAnalyzer(self._db_path)
        tables = analyzer.sales_tables()  # raises NoDataError if there are no sales
        files = []
        for name, table in tables.items():
            path = self._export_path(f"report_{name}.csv")
            table.to_csv(path, index=False, encoding="utf-8-sig")
            files.append(f"exports/{path.name}")
        logger.info("Exported sales reports: %s", files)
        return {"files": files}