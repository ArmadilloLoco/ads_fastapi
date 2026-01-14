from sqlalchemy import Column, Integer, String, Float, DateTime, Text
from datetime import datetime
from .database import Base

class Advertisement(Base):
    __tablename__ = "advertisements"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(100), index=True)
    description = Column(Text)
    price = Column(Float, nullable=False)
    author = Column(String(100), index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)