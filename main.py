from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from database.database_setup import init_db
from routers import (
    customer_router,
    import_export_router,
    inventory_router,
    order_router,
    product_router,
    report_router,
)
from utils.exceptions import HTTP_STATUS_BY_ERROR, InventoryError
from utils.logger import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # create the tables on startup if they do not exist
    logger.info("Server started")
    yield


app = FastAPI(
    title="Inventory & Order Management System",
    description="Backend for managing products, customers, orders and inventory.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(product_router.router)
app.include_router(customer_router.router)
app.include_router(order_router.router)
app.include_router(inventory_router.router)
app.include_router(report_router.router)
app.include_router(import_export_router.router)
@app.exception_handler(InventoryError)
async def inventory_error_handler(request: Request, exc: InventoryError) -> JSONResponse:
    """One place that turns our custom exceptions into HTTP responses."""
    status_code = HTTP_STATUS_BY_ERROR.get(type(exc), 400)
    logger.warning("%s %s -> %s: %s", request.method, request.url.path, status_code, exc)
    return JSONResponse(status_code=status_code, content={"detail": str(exc)})


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Last safety net: log the error and return a clean 500 instead of crashing."""
    logger.exception("Unexpected error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/", tags=["Root"])
def root():
    return {"message": "Inventory & Order Management System is running", "docs": "/docs"}