from datetime import datetime
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from .database import Base


class CampusZone(Base):
    __tablename__ = "campus_zones"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    zone_type = Column(String(50), nullable=False)
    target_reduction_pct = Column(Float, default=15.0)

    activities = relationship("ActivityLog", back_populates="zone", cascade="all, delete")
    initiatives = relationship("ReductionInitiative", back_populates="target_zone")


class EmissionFactor(Base):
    __tablename__ = "emission_factors"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(50), nullable=False)
    unit = Column(String(30), nullable=False)
    kg_co2e_per_unit = Column(Float, nullable=False)


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    zone_id = Column(Integer, ForeignKey("campus_zones.id"), nullable=False)
    category = Column(String(50), nullable=False)
    quantity = Column(Float, nullable=False)
    unit = Column(String(30), nullable=False)
    month_year = Column(String(7), nullable=False)
    co2e_kg = Column(Float, nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    zone = relationship("CampusZone", back_populates="activities")


class ReductionInitiative(Base):
    __tablename__ = "reduction_initiatives"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(150), nullable=False)
    category = Column(String(50), nullable=False)
    target_zone_id = Column(Integer, ForeignKey("campus_zones.id"), nullable=True)
    estimated_monthly_saving_kg = Column(Float, nullable=False)
    status = Column(String(30), default="Planned")

    target_zone = relationship("CampusZone", back_populates="initiatives")