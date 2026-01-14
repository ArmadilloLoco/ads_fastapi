from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_
from typing import List, Optional
from . import models, schemas, database

app = FastAPI(title="Ads Service")

@app.on_event("startup")
async def init_models():
    async with database.engine.begin() as conn:
        await conn.run_sync(models.Base.metadata.create_all)

@app.post(
    "/advertisement",
    response_model=schemas.Advertisement,
    status_code=status.HTTP_201_CREATED
)
async def create_ad(
    ad: schemas.AdvertisementCreate,
    db: AsyncSession = Depends(database.get_db)
):
    db_ad = models.Advertisement(**ad.model_dump())
    db.add(db_ad)
    await db.commit()
    await db.refresh(db_ad)
    return db_ad

@app.patch("/advertisement/{advertisement_id}", response_model=schemas.Advertisement)
async def update_ad(
    advertisement_id: int,
    ad_update: schemas.AdvertisementUpdate,
    db: AsyncSession = Depends(database.get_db)
):
    result = await db.execute(
        select(models.Advertisement).filter(models.Advertisement.id == advertisement_id)
    )
    db_ad = result.scalar_one_or_none()
    if not db_ad:
        raise HTTPException(status_code=404, detail="Advertisement not found")

    update_data = ad_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_ad, key, value)

    await db.commit()
    await db.refresh(db_ad)
    return db_ad

@app.delete("/advertisement/{advertisement_id}")
async def delete_ad(
    advertisement_id: int,
    db: AsyncSession = Depends(database.get_db)
):
    result = await db.execute(
        select(models.Advertisement).filter(models.Advertisement.id == advertisement_id)
    )
    db_ad = result.scalar_one_or_none()
    if not db_ad:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    await db.delete(db_ad)
    await db.commit()
    return {"detail": "Deleted"}

@app.get("/advertisement/{advertisement_id}", response_model=schemas.Advertisement)
async def get_ad(
    advertisement_id: int,
    db: AsyncSession = Depends(database.get_db)
):
    result = await db.execute(
        select(models.Advertisement).filter(models.Advertisement.id == advertisement_id)
    )
    db_ad = result.scalar_one_or_none()
    if not db_ad:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    return db_ad

@app.get("/advertisement", response_model=List[schemas.Advertisement])
async def search_ads(
    title: Optional[str] = None,
    description: Optional[str] = None,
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
    if description:
        query = query.where(models.Advertisement.description.ilike(f"%{description}%"))
    if author:
        query = query.where(models.Advertisement.author.ilike(f"%{author}%"))
    if price_min is not None:
        query = query.where(models.Advertisement.price >= price_min)
    if price_max is not None:
        query = query.where(models.Advertisement.price <= price_max)

    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()