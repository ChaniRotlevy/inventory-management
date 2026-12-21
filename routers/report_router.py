from fastapi import APIRouter, Query
from analytics import charts
from services.report_service import ReportGenerator

router = APIRouter(prefix="/reports", tags=["Reports"])
generator = ReportGenerator()


@router.get("/summary")
def get_summary():
    return generator.summary()


@router.get("/top-products")
def get_top_products(limit: int = Query(5, ge=1, le=50)):
    return generator.top_products(limit)


@router.get("/monthly-sales")
def get_monthly_sales():
    return generator.monthly_sales()


@router.get("/categories")
def get_sales_by_category():
    return generator.sales_by_category()


@router.get("/low-stock")
def get_low_stock_report():
    return generator.low_stock()
@router.post("/charts")
def generate_charts():
    """Create the 3 chart images in exports/charts."""
    paths = charts.generate_all_charts()
    return {"folder": "exports/charts", "files": [p.name for p in paths]}