from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

class AdvertisementBase(BaseModel):
    title: str = Field(..., min_length=3, max_length=100)
    description: str = Field(..., min_length=3)
    price: float = Field(..., gt=0)
    author: str = Field(..., min_length=3, max_length=100)

class AdvertisementCreate(AdvertisementBase):
    pass

class AdvertisementUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=100)
    description: Optional[str] = Field(None, min_length=3)
    price: Optional[float] = Field(None, gt=0)
    author: Optional[str] = Field(None, min_length=3, max_length=100)

class Advertisement(AdvertisementBase):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}