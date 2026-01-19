from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Table, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import UUID
import uuid
from .database import Base


# Промежуточная таблица для связи пользователей и ролей
user_roles = Table(
    "user_role_relation",
    Base.metadata,
    Column("user_id", ForeignKey("users.id")),
    Column("role_id", ForeignKey("roles.id")),
)

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(128), nullable=False)
    roles = relationship("Role", secondary=user_roles, back_populates="users")
    tokens = relationship("Token", back_populates="user", cascade="all, delete-orphan")

class Role(Base):
    __tablename__ = "roles"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False)
    users = relationship("User", secondary=user_roles, back_populates="roles")

class Token(Base):
    __tablename__ = "tokens"
    id = Column(Integer, primary_key=True, index=True)
    token = Column(UUID(as_uuid=True), default=uuid.uuid4, unique=True, nullable=False)
    creation_time = Column(DateTime(timezone=True), server_default=func.now())
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    user = relationship("User", back_populates="tokens")

class Advertisement(Base):
    __tablename__ = "advertisements"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), index=True)
    description = Column(String, nullable=False)
    price = Column(Float, nullable=False)
    author = Column(String(100), index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    owner = relationship("User")

from fastapi import HTTPException
from . import models

def is_admin(user: models.User) -> bool:
    return any(role.name == "admin" for role in user.roles)

def check_own_resource(user: models.User, owner_id: int):
    """Проверяет, может ли пользователь управлять ресурсом (своим или как админ)"""
    if user.id == owner_id:
        return True
    if is_admin(user):
        return True
    raise HTTPException(status_code=403, detail="Not your resource")

def require_auth(user: models.User):
    """Прроверка, что пользователь авторизован"""
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")