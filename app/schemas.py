from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class AdvertisementBase(BaseModel):
    title: str
    description: str
    price: float
    author: str

class AdvertisementCreate(AdvertisementBase):
    pass

class AdvertisementUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    author: Optional[str] = None

class Advertisement(AdvertisementBase):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}