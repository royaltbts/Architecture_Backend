from sqlalchemy import Column, Integer, String, Float, Boolean
from app.database.db import Base

class Material(Base):
    __tablename__ = "materials"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String, nullable=False)
    name = Column(String, nullable=False)
    brand = Column(String, nullable=False)
    quality = Column(String, default="Standard")
    unit = Column(String, nullable=False)  # sqft / rft / fixed
    rate = Column(Float, nullable=False)
    wastage_percent = Column(Float, default=0.0)
    is_active = Column(Boolean, default=True)

