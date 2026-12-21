from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ProductCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "name": "Pen",
                    "description": "Blue ballpoint pen",
                    "category": "Office",
                    "price": 2.5,
                    "quantity": 100,
                    "minimum_stock": 20,
                }
            ]
        }
    )

    id: Optional[int] = Field(None, gt=0, description="Optional. Leave empty for an automatic ID")
    name: str = Field(..., min_length=1, max_length=100)
    description: str = ""
    category: str = Field("General", min_length=1, max_length=50)
    price: float = Field(..., ge=0)
    quantity: int = Field(0, ge=0)
    minimum_stock: int = Field(0, ge=0)
class ProductUpdate(BaseModel):
    """All fields are optional - only the fields that are sent will change.

    There is no quantity here: stock changes go through /inventory.
    """

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    category: Optional[str] = Field(None, min_length=1, max_length=50)
    price: Optional[float] = Field(None, ge=0)
    minimum_stock: Optional[int] = Field(None, ge=0)


class ProductResponse(BaseModel):
    id: int
    name: str
    description: str
    category: str
    price: float
    quantity: int
    minimum_stock: int
    created_at: str
