from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class CustomerCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"full_name": "Dana Levi", "email": "dana@example.com", "phone": "050-1234567"}
            ]
        }
    )

    full_name: str = Field(..., min_length=1, max_length=100)
    email: str = Field(..., max_length=120)
    phone: str = Field("", max_length=30)


class CustomerUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=1, max_length=100)
    email: Optional[str] = Field(None, max_length=120)
    phone: Optional[str] = Field(None, max_length=30)


class CustomerResponse(BaseModel):
    id: int
    full_name: str
    email: str
    phone: str
    created_at: str
