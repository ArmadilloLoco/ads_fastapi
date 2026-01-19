from fastapi import FastAPI, Depends, HTTPException, status, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload
from sqlalchemy import select
from typing import List, Optional
from uuid import UUID
from datetime import datetime, timedelta
from . import models, schemas, database, auth


app = FastAPI(title="Ads Service with Auth")

@app.on_event("startup")
async def init_models_and_roles():
    async with database.engine.begin() as conn:
        await conn.run_sync(models.Base.metadata.create_all)

    async with database.SessionLocal() as session:
        # Проверяем наличие ролей
        result = await session.execute(select(models.Role).where(models.Role.name.in_(["user", "admin"])))
        existing = {r.name for r in result.scalars()}
        if "user" not in existing:
            session.add(models.Role(name="user"))
        if "admin" not in existing:
            session.add(models.Role(name="admin"))
        await session.commit()

# AUTH
@app.post("/login", response_model=schemas.TokenResponse)
async def login(
    data: schemas.LoginRequest,
    db: AsyncSession = Depends(database.get_db)
):
    user = await auth.authenticate_user(db, data.username, data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    token = await auth.create_token(db, user.id)
    return {"token": token.token}

def get_token_from_header(authorization: str = Header(...)) -> UUID:
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Invalid token format")
    try:
        return UUID(authorization[7:])
    except ValueError:
        raise HTTPException(401, "Invalid token")

async def get_optional_user(
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(database.get_db)
) -> Optional[models.User]:
    if not authorization:
        return None
    token_str = authorization[7:] if authorization.startswith("Bearer ") else authorization
    try:
        token_uuid = UUID(token_str)
    except ValueError:
        return None
    cutoff = datetime.utcnow() - timedelta(seconds=auth.TOKEN_TTL)
    result = await db.execute(
        select(models.Token)
        .where(models.Token.token == token_uuid, models.Token.creation_time >= cutoff)
        .join(models.User)
    )
    db_token = result.scalar_one_or_none()
    return db_token.user if db_token else None

# USERS
@app.post("/user", response_model=schemas.UserResponse, status_code=201)
async def create_user(
    user_in: schemas.UserCreate,
    db: AsyncSession = Depends(database.get_db)
):
    # Проверка существования пользователя
    existing = await db.execute(select(models.User).where(models.User.username == user_in.username))
    if existing.scalar_one_or_none():
        raise HTTPException(400, "Username already exists")
    
    # Получаем роль "user"
    result = await db.execute(select(models.Role).where(models.Role.name == "user"))
    role = result.scalar_one_or_none()
    if not role:
        role = models.Role(name="user")
        db.add(role)
        admin_role = models.Role(name="admin")
        db.add(admin_role)
        await db.commit()
        # После коммита нужно обновить роль (или повторно запросить)
        result = await db.execute(select(models.Role).where(models.Role.name == "user"))
        role = result.scalar_one_or_none()

    hashed_pw = auth.get_password_hash(user_in.password)
    db_user = models.User(username=user_in.username, password_hash=hashed_pw)
    db_user.roles.append(role)
    db.add(db_user)
    await db.commit()

    result = await db.execute(
        select(models.User)
        .options(joinedload(models.User.roles))
        .where(models.User.id == db_user.id)
        .limit(1)
    )
    db_user_with_roles = result.unique().scalar_one_or_none()
    return db_user_with_roles

@app.get("/user/{user_id}", response_model=schemas.UserResponse)
async def get_user(
    user_id: int,
    db: AsyncSession = Depends(database.get_db)
):
    result = await db.execute(
        select(models.User)
        .options(joinedload(models.User.roles))
        .where(models.User.id == user_id)
    )
    user = result.unique().scalar_one_or_none()
    if not user:
        raise HTTPException(404, "User not found")
    return user

@app.patch("/user/{user_id}", response_model=schemas.UserResponse)
async def update_user(
    user_id: int,
    user_update: schemas.UserUpdate,
    current_user: models.User = Depends(auth.get_current_user),
    db: AsyncSession = Depends(database.get_db)
):
    if current_user.id != user_id and "admin" not in [r.name for r in current_user.roles]:
        raise HTTPException(403, "Not your profile")
    
    # Получаем пользователя с ролями для проверки
    result = await db.execute(select(models.User).where(models.User.id == user_id))
    db_user = result.scalar_one_or_none()
    if not db_user:
        raise HTTPException(404, "User not found")

    if user_update.username:
        db_user.username = user_update.username
    if user_update.password:
        db_user.password_hash = auth.get_password_hash(user_update.password)
    
    await db.commit()
    await db.refresh(db_user)

    result = await db.execute(
        select(models.User)
        .options(joinedload(models.User.roles))
        .where(models.User.id == user_id)
    )
    user_with_roles = result.unique().scalar_one_or_none()
    return user_with_roles

@app.delete("/user/{user_id}")
async def delete_user(
    user_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: AsyncSession = Depends(database.get_db)
):
    if current_user.id != user_id and "admin" not in [r.name for r in current_user.roles]:
        raise HTTPException(403, "Not your profile")
    
    result = await db.execute(select(models.User).where(models.User.id == user_id))
    db_user = result.scalar_one_or_none()
    if not db_user:
        raise HTTPException(404, "User not found")
    
    await db.delete(db_user)
    await db.commit()
    return {"detail": "Deleted"}

# ADVERTISEMENTS
@app.post("/advertisement", response_model=schemas.AdvertisementResponse, status_code=201)
async def create_ad(
    ad: schemas.AdvertisementCreate,
    current_user: models.User = Depends(auth.get_current_user),
    db: AsyncSession = Depends(database.get_db)
):
    db_ad = models.Advertisement(
        **ad.model_dump(),
        owner_id=current_user.id
    )
    db.add(db_ad)
    await db.commit()
    await db.refresh(db_ad)
    return db_ad

@app.get("/advertisement/{ad_id}", response_model=schemas.AdvertisementResponse)
async def get_ad(
    ad_id: int,
    db: AsyncSession = Depends(database.get_db)
):
    result = await db.execute(select(models.Advertisement).where(models.Advertisement.id == ad_id))
    ad = result.scalar_one_or_none()
    if not ad:
        raise HTTPException(404, "Advertisement not found")
    return ad

@app.patch("/advertisement/{ad_id}", response_model=schemas.AdvertisementResponse)
async def update_ad(
    ad_id: int,
    ad_update: schemas.AdvertisementUpdate,
    current_user: models.User = Depends(auth.get_current_user),  # ← всегда авторизованный
    db: AsyncSession = Depends(database.get_db)
):
    result = await db.execute(select(models.Advertisement).where(models.Advertisement.id == ad_id))
    db_ad = result.scalar_one_or_none()
    if not db_ad:
        raise HTTPException(404, "Advertisement not found")

    # Проверка прав
    auth.check_own_resource(current_user, db_ad.owner_id)

    for key, value in ad_update.model_dump(exclude_unset=True).items():
        setattr(db_ad, key, value)
    
    await db.commit()
    await db.refresh(db_ad)
    return db_ad

@app.delete("/advertisement/{ad_id}")
async def delete_ad(
    ad_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: AsyncSession = Depends(database.get_db)
):
    result = await db.execute(select(models.Advertisement).where(models.Advertisement.id == ad_id))
    db_ad = result.scalar_one_or_none()
    if not db_ad:
        raise HTTPException(404, "Advertisement not found")
    
    if db_ad.owner_id != current_user.id and "admin" not in [r.name for r in current_user.roles]:
        raise HTTPException(403, "Not your advertisement")
    
    await db.delete(db_ad)
    await db.commit()
    return {"detail": "Deleted"}

@app.get("/advertisement", response_model=List[schemas.AdvertisementResponse])
async def search_ads(
    title: Optional[str] = None,
    author: Optional[str] = None,
    price_min: Optional[float] = None,
    price_max: Optional[float] = None,
    limit: int = 100,
    offset: int = 0,
    db: AsyncSession = Depends(database.get_db)
):
    query = select(models.Advertisement)
    if title:
        query = query.where(models.Advertisement.title.ilike(f"%{title}%"))
    if author:
        query = query.where(models.Advertisement.author.ilike(f"%{author}%"))
    if price_min is not None:
        query = query.where(models.Advertisement.price >= price_min)
    if price_max is not None:
        query = query.where(models.Advertisement.price <= price_max)
    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()