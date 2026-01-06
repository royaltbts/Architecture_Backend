from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean
from datetime import datetime
from app.database.db import Base

class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    client_name = Column(String, nullable=False)
    project_name = Column(String, nullable=False)
    location = Column(String, nullable=False)
    project_type = Column(String, nullable=False)  # Residential / Commercial
    status = Column(String, default="Draft")
    total_cost = Column(Float, default=0.0)
    design_fee_type = Column(String, nullable=True)  # "PERCENT" or "FIXED"
    design_fee_value = Column(Float, default=0.0)
    design_fee_amount = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)					
    gst_enabled = Column(Boolean, default=True)
    gst_percent = Column(Float, default=18.0)
    gst_amount = Column(Float, default=0.0)
    grand_total = Column(Float, default=0.0)

