from fastapi import APIRouter, Query

from services.import_export_service import ImportExportService

router = APIRouter(prefix="/data", tags=["Import / Export"])
service = ImportExportService()


@router.post("/import/products")
def import_products(file_name: str = Query("products.csv", description="A CSV file inside the data folder")):
    return service.import_products_csv(file_name)


@router.post("/import/customers")
def import_customers(file_name: str = Query("customers.json", description="A JSON file inside the data folder")):
    return service.import_customers_json(file_name)


@router.post("/export/products")
def export_products():
    return service.export_products_csv()


@router.post("/export/orders")
def export_orders():
    return service.export_orders_excel()


@router.post("/export/sales-reports")
def export_sales_reports():
    return service.export_sales_reports_csv()