import os
from datetime import datetime, timedelta, timezone
from typing import Optional, List
import bcrypt
from jose import jwt, JWTError
from fastapi import Depends, HTTPException, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from . import models, database

# Секретный ключ из переменной окружения
SECRET_KEY = os.getenv("JWT_SECRET", "jwt-secret")
ALGORITHM = "HS256"
TOKEN_TTL = 48 * 3600  # 48 часов

def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

async def authenticate_user(db: AsyncSession, username: str, password: str):
    result = await db.execute(select(models.User).where(models.User.username == username))
    user = result.scalar_one_or_none()
    if not user or not verify_password(password, user.password_hash):
        return None
    return user

def create_jwt_token(user_id: int, roles: List[str]) -> str:
    """Создаёт JWT-токен с user_id и ролями"""
    expire = datetime.now(timezone.utc) + timedelta(seconds=TOKEN_TTL)
    payload = {
        "sub": str(user_id),
        "roles": roles,
        "exp": expire
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

async def get_user_by_id(db: AsyncSession, user_id: int):
    result = await db.execute(select(models.User).where(models.User.id == user_id))
    return result.scalar_one_or_none()

async def get_current_user(
    authorization: str = Header(...),
    db: AsyncSession = Depends(database.get_db)
):
    credentials_exception = HTTPException(
        status_code=401,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not authorization.startswith("Bearer "):
        raise credentials_exception
    token = authorization[7:]
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload.get("sub"))
        if user_id is None:
            raise credentials_exception
    except (JWTError, ValueError):
        raise credentials_exception

    user = await get_user_by_id(db, user_id)
    if user is None:
        raise credentials_exception
    return user

async def get_optional_user(
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(database.get_db)
) -> Optional[models.User]:
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization[7:]
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload.get("sub"))
        if user_id is None:
            return None
    except (JWTError, ValueError):
        return None

    return await get_user_by_id(db, user_id)

def is_admin(user: models.User) -> bool:
    return any(role.name == "admin" for role in user.roles)

def check_own_resource(user: models.User, owner_id: int):
    if user.id == owner_id or is_admin(user):
        return
    raise HTTPException(status_code=403, detail="Not your resource")