from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey
from app.database.db import Base

class Space(Base):
    __tablename__ = "spaces"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"))
    space_type = Column(String, nullable=False)
    space_name = Column(String, nullable=True)

    length = Column(Float, nullable=True)
    width = Column(Float, nullable=True)
    height = Column(Float, nullable=True)

    final_cost = Column(Float, default=0.0)
    is_overridden = Column(Boolean, default=False)

