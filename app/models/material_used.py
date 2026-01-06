from sqlalchemy import Column, Integer, Float, ForeignKey
from app.database.db import Base

class MaterialUsed(Base):
    __tablename__ = "materials_used"

    id = Column(Integer, primary_key=True, index=True)
    space_id = Column(Integer, ForeignKey("spaces.id"))
    material_id = Column(Integer, ForeignKey("materials.id"))

    quantity = Column(Float, nullable=False)
    rate_used = Column(Float, nullable=False)
    cost = Column(Float, nullable=False)

