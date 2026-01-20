from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional, List


# Auth
class LoginRequest(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    token: str 

# User
class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)

class UserCreate(UserBase):
    password: str = Field(..., min_length=6, max_length=72)

class UserUpdate(BaseModel):
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    password: Optional[str] = Field(None, min_length=6)

class RoleResponse(BaseModel):
    name: str

    model_config = ConfigDict(from_attributes=True)

class UserResponse(UserBase):
    id: int
    roles: List[RoleResponse] = []

class PublicUserResponse(BaseModel):
    id: int
    username: str

    model_config = ConfigDict(from_attributes=True)

# Advertisement
class AdvertisementBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1)
    price: float = Field(..., gt=0)
    author: str = Field(..., min_length=1, max_length=100)

class AdvertisementCreate(AdvertisementBase):
    pass

class AdvertisementUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, min_length=1)
    price: Optional[float] = Field(None, gt=0)
    author: Optional[str] = Field(None, min_length=1, max_length=100)

class AdvertisementResponse(AdvertisementBase):
    id: int
    owner_id: int
    created_at: datetime

    model_config = {"from_attributes": True}