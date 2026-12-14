from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# --- Campus Zones ---
class ZoneCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    zone_type: str = Field(..., min_length=2, max_length=50)
    target_reduction_pct: float = Field(default=15.0, ge=0, le=100)


class ZoneResponse(ZoneCreate):
    id: int

    class Config:
        from_attributes = True


# --- Emission Factors ---
class EmissionFactorBase(BaseModel):
    category: str
    unit: str
    kg_co2e_per_unit: float = Field(..., gt=0)


class EmissionFactorResponse(EmissionFactorBase):
    id: int

    class Config:
        from_attributes = True


# --- Activity Logs ---
class ActivityCreate(BaseModel):
    zone_id: int
    category: str = Field(..., pattern="^(electricity|transport|water|waste)$")
    quantity: float = Field(..., gt=0)
    unit: str
    month_year: str = Field(..., pattern=r"^\d{4}-\d{2}$")  # e.g., "2026-11"
    notes: Optional[str] = None


class ActivityResponse(BaseModel):
    id: int
    zone_id: int
    zone_name: Optional[str] = None
    category: str
    quantity: float
    unit: str
    month_year: str
    co2e_kg: float
    notes: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# --- Reduction Initiatives ---
class InitiativeCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=150)
    category: str = Field(..., pattern="^(electricity|transport|water|waste|general)$")
    target_zone_id: Optional[int] = None
    estimated_monthly_saving_kg: float = Field(..., gt=0)
    status: str = Field(default="Planned", pattern="^(Planned|In Progress|Completed)$")


class InitiativeUpdate(BaseModel):
    status: str = Field(..., pattern="^(Planned|In Progress|Completed)$")


class InitiativeResponse(InitiativeCreate):
    id: int
    zone_name: Optional[str] = None

    class Config:
        from_attributes = True