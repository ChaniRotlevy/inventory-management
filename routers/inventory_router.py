from typing import Optional

from fastapi import APIRouter

from schemas.inventory_schema import InventoryTransactionResponse, StockChange
from schemas.product_schema import ProductResponse
from services.inventory_service import InventoryManager

router = APIRouter(prefix="/inventory", tags=["Inventory"])
manager = InventoryManager()


@router.get("", response_model=list[ProductResponse])
def get_inventory():
    return [p.to_dict() for p in manager.get_stock_levels()]


@router.get("/out-of-stock", response_model=list[ProductResponse])
def get_out_of_stock():
    return [p.to_dict() for p in manager.get_out_of_stock()]


@router.get("/low-stock", response_model=list[ProductResponse])
def get_low_stock():
    return [p.to_dict() for p in manager.get_low_stock()]


@router.get("/transactions", response_model=list[InventoryTransactionResponse])
def get_transactions(product_id: Optional[int] = None):
    return [t.to_dict() for t in manager.get_history(product_id)]
@router.post("/{product_id}/add", response_model=ProductResponse)
def add_stock(product_id: int, data: StockChange):
    product = manager.add_stock(product_id, data.quantity, data.description or "Manual stock in")
    return product.to_dict()


@router.post("/{product_id}/remove", response_model=ProductResponse)
def remove_stock(product_id: int, data: StockChange):
    product = manager.remove_stock(product_id, data.quantity, data.description or "Manual stock out")
    return product.to_dict()