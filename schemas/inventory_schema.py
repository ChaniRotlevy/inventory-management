from typing import Optional

from pydantic import BaseModel, Field

from models.inventory_transaction import TransactionType


class StockChange(BaseModel):
    quantity: int = Field(..., gt=0)
    description: Optional[str] = Field(None, max_length=200)


class InventoryTransactionResponse(BaseModel):
    id: int
    product_id: int
    transaction_type: TransactionType
    quantity: int
    created_at: str
    description: str
