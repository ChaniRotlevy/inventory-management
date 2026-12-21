from typing import Optional

from fastapi import APIRouter, status

from schemas.customer_schema import CustomerCreate, CustomerResponse, CustomerUpdate
from schemas.order_schema import OrderResponse
from services.customer_service import CustomerService

router = APIRouter(prefix="/customers", tags=["Customers"])
service = CustomerService()


@router.get("", response_model=list[CustomerResponse])
def list_customers(name: Optional[str] = None):
    """All customers. Add ?name=... to search by name."""
    customers = service.search_by_name(name) if name else service.get_all_customers()
    return [c.to_dict() for c in customers]


@router.get("/{customer_id}", response_model=CustomerResponse)
def get_customer(customer_id: int):
    return service.get_customer(customer_id).to_dict()


@router.post("", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def create_customer(data: CustomerCreate):
    return service.add_customer(data.full_name, data.email, data.phone).to_dict()


@router.put("/{customer_id}", response_model=CustomerResponse)
def update_customer(customer_id: int, data: CustomerUpdate):
    fields = data.model_dump(exclude_unset=True)
    return service.update_customer(customer_id, **fields).to_dict()


@router.delete("/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_customer(customer_id: int):
    service.delete_customer(customer_id)


@router.get("/{customer_id}/orders", response_model=list[OrderResponse])
def get_customer_orders(customer_id: int):
    return [o.to_dict() for o in service.get_customer_orders(customer_id)]