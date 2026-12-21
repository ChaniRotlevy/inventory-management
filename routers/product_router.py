from typing import Optional

from fastapi import APIRouter, Query, status

from schemas.product_schema import ProductCreate, ProductResponse, ProductUpdate
from services.product_service import ProductService

router = APIRouter(prefix="/products", tags=["Products"])
service = ProductService()


@router.get("", response_model=list[ProductResponse])
def list_products():
    return [p.to_dict() for p in service.get_all_products()]


# NOTE: /search and /low-stock must come BEFORE /{product_id},
# otherwise FastAPI treats the words "search" / "low-stock" as a product_id.
@router.get("/search", response_model=list[ProductResponse])
def search_products(
    name: Optional[str] = None,
    category: Optional[str] = None,
    min_price: Optional[float] = Query(None, ge=0),
    max_price: Optional[float] = Query(None, ge=0),
    sort_by: Optional[str] = Query(None, description="price | quantity | name"),
    descending: bool = False,
):
    products = service.search_products(name, category, min_price, max_price, sort_by, descending)
    return [p.to_dict() for p in products]


@router.get("/low-stock", response_model=list[ProductResponse])
def low_stock_products():
    return [p.to_dict() for p in service.get_low_stock()]


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(product_id: int):
    return service.get_product(product_id).to_dict()


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(data: ProductCreate):
    product = service.add_product(
        name=data.name,
        price=data.price,
        quantity=data.quantity,
        minimum_stock=data.minimum_stock,
        category=data.category,
        description=data.description,
        product_id=data.id,
    )
    return product.to_dict()


@router.put("/{product_id}", response_model=ProductResponse)
def update_product(product_id: int, data: ProductUpdate):
    fields = data.model_dump(exclude_unset=True)  # only what the client really sent
    return service.update_product(product_id, **fields).to_dict()


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int):
    service.delete_product(product_id)