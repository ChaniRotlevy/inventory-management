from typing import Optional

from fastapi import APIRouter, Query, status

from models.order import OrderStatus
from schemas.order_schema import OrderCreate, OrderResponse, OrderStatusUpdate
from services.order_service import OrderManager
from utils.exceptions import ValidationError

router = APIRouter(prefix="/orders", tags=["Orders"])
manager = OrderManager()


@router.get("", response_model=list[OrderResponse])
def list_orders(
    order_status: Optional[OrderStatus] = Query(None, alias="status"),
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
):
    """All orders. Optional filters: ?status=PENDING and/or ?start_date=2026-01-01&end_date=2026-12-31"""
    if start_date or end_date:
        if not (start_date and end_date):
            raise ValidationError("start_date and end_date must be sent together")
        orders = manager.get_orders_by_date(start_date, end_date)
        if order_status:
            orders = [o for o in orders if o.status == order_status]
    elif order_status:
        orders = manager.get_orders_by_status(order_status)
    else:
        orders = manager.get_all_orders()
    return [o.to_dict() for o in orders]


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(order_id: int):
    return manager.get_order(order_id).to_dict()


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(data: OrderCreate):
    items = [(item.product_id, item.quantity) for item in data.items]
    return manager.create_order(data.customer_id, items).to_dict()


@router.patch("/{order_id}/status", response_model=OrderResponse)
def update_order_status(order_id: int, data: OrderStatusUpdate):
    return manager.update_status(order_id, data.status).to_dict()


@router.post("/{order_id}/cancel", response_model=OrderResponse)
def cancel_order(order_id: int):
    return manager.cancel_order(order_id).to_dict()