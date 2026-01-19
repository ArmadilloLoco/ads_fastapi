from typing import Optional
from fastapi import Depends, HTTPException, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import joinedload
from datetime import datetime, timedelta
from uuid import UUID
import bcrypt
from . import models, database


TOKEN_TTL = 48 * 3600  # 48 часов

def get_password_hash(password: str) -> str:
    """Хеширует пароль с помощью bcrypt"""
    pwd_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pwd_bytes, salt).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Проверяет пароль"""
    return bcrypt.checkpw(
        plain_password.encode('utf-8'),
        hashed_password.encode('utf-8')
    )

async def authenticate_user(db: AsyncSession, username: str, password: str):
    result = await db.execute(select(models.User).where(models.User.username == username))
    user = result.scalar_one_or_none()
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user

async def create_token(db: AsyncSession, user_id: int):
    token = models.Token(user_id=user_id)
    db.add(token)
    await db.commit()
    await db.refresh(token)
    return token

async def get_current_user(
    authorization: str = Header(...),
    db: AsyncSession = Depends(database.get_db)
) -> models.User:
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Invalid token format")
    try:
        token_uuid = UUID(authorization[7:])
    except ValueError:
        raise HTTPException(401, "Invalid token")

    cutoff = datetime.utcnow() - timedelta(seconds=TOKEN_TTL)
    result = await db.execute(
        select(models.Token)
        .join(models.User)
        .where(
            models.Token.token == token_uuid,
            models.Token.creation_time >= cutoff
        )
        .options(joinedload(models.Token.user))
    )
    db_token = result.scalar_one_or_none()
    if not db_token:
        raise HTTPException(401, "Invalid or expired token")
    return db_token.user

async def get_optional_user(
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(database.get_db)
) -> Optional[models.User]:
    if not authorization or not authorization.startswith("Bearer "):
        return None
    try:
        token_uuid = UUID(authorization[7:])
    except ValueError:
        return None

    cutoff = datetime.utcnow() - timedelta(seconds=TOKEN_TTL)
    result = await db.execute(
        select(models.Token)
        .where(models.Token.token == token_uuid, models.Token.creation_time >= cutoff)
        .join(models.User)
    )
    db_token = result.scalar_one_or_none()
    return db_token.user if db_token else None

def is_admin(user: models.User) -> bool:
    return any(role.name == "admin" for role in user.roles)

def check_own_resource(user: models.User, owner_id: int):
    if user.id == owner_id or is_admin(user):
        return
    raise HTTPException(403, "Not your resource")