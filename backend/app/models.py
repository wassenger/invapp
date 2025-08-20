from typing import Optional, Literal
from pydantic import BaseModel, Field, field_validator
from datetime import datetime

ProductStatus = Literal["active", "inactive", "disabled"]

class BulkLock(BaseModel):
    job_id: Optional[str] = None
    locked_at: Optional[datetime] = None
    reason: Optional[str] = None

class ProductBase(BaseModel):
    sku: str
    barcode: str
    name: str
    price: float = 0.0
    location: Optional[str] = None
    description: Optional[str] = None
    status: ProductStatus = "active"
    image_url: Optional[str] = None

    @field_validator("price")
    @classmethod
    def non_negative_price(cls, v: float):
        if v is None:
            return 0.0
        if v < 0:
            raise ValueError("price cannot be negative")
        return v

class ProductCreate(ProductBase):
    pass

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    price: Optional[float] = None
    location: Optional[str] = None
    description: Optional[str] = None
    status: Optional[ProductStatus] = None
    image_url: Optional[str] = None

    @field_validator("price")
    @classmethod
    def non_negative_price(cls, v: Optional[float]):
        if v is None:
            return v
        if v < 0:
            raise ValueError("price cannot be negative")
        return v

class ProductDB(ProductBase):
    id: str | None = Field(default=None, alias="_id")
    created_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_by: Optional[str] = None
    updated_at: Optional[datetime] = None
    bulk_lock: Optional[BulkLock] = None

class UserBase(BaseModel):
    email: str
    full_name: Optional[str] = None
    role: Literal["checker", "keeper", "admin"] = "checker"

class UserCreate(UserBase):
    password: str

class UserDB(UserBase):
    id: str | None = Field(default=None, alias="_id")
    hashed_password: str
    is_active: bool = True
    oauth_google_id: Optional[str] = None
    created_at: Optional[datetime] = None

class AuditLog(BaseModel):
    event_type: str
    product_id: Optional[str] = None
    user_id: Optional[str] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.utcnow())
    before: Optional[dict] = None
    after: Optional[dict] = None
    ip: Optional[str] = None
