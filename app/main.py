from fastapi import FastAPI, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from . import models, schemas, database

app = FastAPI(title="Ads Service")

# Создаём таблицы при запуске (только для SQLite/dev)
models.Base.metadata.create_all(bind=database.engine)

def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/advertisement", response_model=schemas.Advertisement)
def create_ad(ad: schemas.AdvertisementCreate, db: Session = Depends(get_db)):
    db_ad = models.Advertisement(**ad.model_dump())
    db.add(db_ad)
    db.commit()
    db.refresh(db_ad)
    return db_ad

@app.patch("/advertisement/{advertisement_id}", response_model=schemas.Advertisement)
def update_ad(
    advertisement_id: int,
    ad_update: schemas.AdvertisementUpdate,
    db: Session = Depends(get_db)
):
    db_ad = db.query(models.Advertisement).filter(models.Advertisement.id == advertisement_id).first()
    if not db_ad:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    
    update_data = ad_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_ad, key, value)
    
    db.commit()
    db.refresh(db_ad)
    return db_ad

@app.delete("/advertisement/{advertisement_id}")
def delete_ad(advertisement_id: int, db: Session = Depends(get_db)):
    db_ad = db.query(models.Advertisement).filter(models.Advertisement.id == advertisement_id).first()
    if not db_ad:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    db.delete(db_ad)
    db.commit()
    return {"detail": "Deleted"}

@app.get("/advertisement/{advertisement_id}", response_model=schemas.Advertisement)
def get_ad(advertisement_id: int, db: Session = Depends(get_db)):
    db_ad = db.query(models.Advertisement).filter(models.Advertisement.id == advertisement_id).first()
    if not db_ad:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    return db_ad

@app.get("/advertisement", response_model=List[schemas.Advertisement])
def search_ads(request: Request, db: Session = Depends(get_db)):
    query = db.query(models.Advertisement)
    filters = {}

    # Извлекаем все параметры из query string
    for key, value in request.query_params.items():
        if hasattr(models.Advertisement, key):
            filters[key] = value

    # Применяем фильтрацию
    for attr, value in filters.items():
        column = getattr(models.Advertisement, attr)
        query = query.filter(column == value)

    return query.all()