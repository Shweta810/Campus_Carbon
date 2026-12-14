from typing import Optional
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func
from sqlalchemy.orm import Session
from . import carbon_engine, models, schemas
from .database import Base, SessionLocal, engine, get_db

app = FastAPI(
    title="Campus Carbon Footprint Reduction API",
    version="1.0.0",
    description="Backend API for tracking campus electricity, transport, water, and waste emissions.",
)

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=[
#         "http://localhost:5173",
#         "http://127.0.0.1:5173",
#     ],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        carbon_engine.seed_default_factors(db)
        carbon_engine.seed_default_zones(db)
    finally:
        db.close()


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "campus-carbon-tracker-api"}


# --- Campus Zones ---
@app.get("/zones", response_model=list[schemas.ZoneResponse])
def list_zones(db: Session = Depends(get_db)):
    return db.query(models.CampusZone).order_by(models.CampusZone.name.asc()).all()


@app.post("/zones", response_model=schemas.ZoneResponse, status_code=201)
def create_zone(payload: schemas.ZoneCreate, db: Session = Depends(get_db)):
    existing = (
        db.query(models.CampusZone)
        .filter(func.lower(models.CampusZone.name) == payload.name.strip().lower())
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="A campus zone with this name already exists.")

    zone = models.CampusZone(
        name=payload.name.strip(),
        zone_type=payload.zone_type.strip(),
        target_reduction_pct=payload.target_reduction_pct,
    )
    db.add(zone)
    db.commit()
    db.refresh(zone)
    return zone


# --- Emission Factors ---
@app.get("/emission-factors", response_model=list[schemas.EmissionFactorResponse])
def list_emission_factors(db: Session = Depends(get_db)):
    return db.query(models.EmissionFactor).order_by(models.EmissionFactor.id.asc()).all()


# --- Activity Logs ---
@app.get("/activities", response_model=list[schemas.ActivityResponse])
def list_activities(
    zone_id: Optional[int] = Query(default=None),
    category: Optional[str] = Query(default=None),
    month_year: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(models.ActivityLog).join(models.CampusZone)

    if zone_id is not None:
        query = query.filter(models.ActivityLog.zone_id == zone_id)
    if category:
        query = query.filter(models.ActivityLog.category == category.lower())
    if month_year:
        query = query.filter(models.ActivityLog.month_year == month_year)

    rows = query.order_by(models.ActivityLog.id.desc()).all()
    return [
        schemas.ActivityResponse(
            id=r.id,
            zone_id=r.zone_id,
            zone_name=r.zone.name if r.zone else None,
            category=r.category,
            quantity=r.quantity,
            unit=r.unit,
            month_year=r.month_year,
            co2e_kg=r.co2e_kg,
            notes=r.notes,
            created_at=r.created_at,
        )
        for r in rows
    ]


@app.post("/activities", response_model=schemas.ActivityResponse, status_code=201)
def create_activity(payload: schemas.ActivityCreate, db: Session = Depends(get_db)):
    zone = db.query(models.CampusZone).filter(models.CampusZone.id == payload.zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="Campus zone not found.")

    co2e_kg = carbon_engine.calculate_co2e_kg(
        db=db,
        category=payload.category,
        unit=payload.unit,
        quantity=payload.quantity,
    )

    log = models.ActivityLog(
        zone_id=payload.zone_id,
        category=payload.category.lower(),
        quantity=payload.quantity,
        unit=payload.unit,
        month_year=payload.month_year,
        co2e_kg=co2e_kg,
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(log)
    db.commit()
    db.refresh(log)

    return schemas.ActivityResponse(
        id=log.id,
        zone_id=log.zone_id,
        zone_name=zone.name,
        category=log.category,
        quantity=log.quantity,
        unit=log.unit,
        month_year=log.month_year,
        co2e_kg=log.co2e_kg,
        notes=log.notes,
        created_at=log.created_at,
    )


@app.delete("/activities/{activity_id}", status_code=204)
def delete_activity(activity_id: int, db: Session = Depends(get_db)):
    log = db.query(models.ActivityLog).filter(models.ActivityLog.id == activity_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="Activity log not found.")
    db.delete(log)
    db.commit()
    return None


# --- Analytics Summary ---
@app.get("/analytics/summary")
def get_analytics_summary(db: Session = Depends(get_db)):
    logs = db.query(models.ActivityLog).join(models.CampusZone).all()
    initiatives = db.query(models.ReductionInitiative).all()

    total_co2e_kg = round(sum(l.co2e_kg for l in logs), 2)
    estimated_monthly_saving_kg = round(
        sum(i.estimated_monthly_saving_kg for i in initiatives if i.status != "Planned")
        or sum(i.estimated_monthly_saving_kg for i in initiatives),
        2,
    )

    cat_map: dict[str, float] = {}
    zone_map: dict[str, float] = {}
    month_map: dict[str, float] = {}

    for l in logs:
        cat_map[l.category] = round(cat_map.get(l.category, 0.0) + l.co2e_kg, 2)
        z_name = l.zone.name if l.zone else f"Zone #{l.zone_id}"
        zone_map[z_name] = round(zone_map.get(z_name, 0.0) + l.co2e_kg, 2)
        month_map[l.month_year] = round(month_map.get(l.month_year, 0.0) + l.co2e_kg, 2)

    by_category = [{"category": k, "co2e_kg": v} for k, v in sorted(cat_map.items(), key=lambda x: -x[1])]
    by_zone = [{"zone": k, "co2e_kg": v} for k, v in sorted(zone_map.items(), key=lambda x: -x[1])]
    monthly_trend = [{"month_year": k, "co2e_kg": v} for k, v in sorted(month_map.items())]

    top_category = by_category[0]["category"] if by_category else "N/A"
    top_zone = by_zone[0]["zone"] if by_zone else "N/A"

    return {
        "total_co2e_kg": total_co2e_kg,
        "total_logs": len(logs),
        "top_category": top_category,
        "top_zone": top_zone,
        "estimated_monthly_saving_kg": estimated_monthly_saving_kg,
        "by_category": by_category,
        "by_zone": by_zone,
        "monthly_trend": monthly_trend,
    }


# --- Recommendations ---
@app.get("/recommendations")
def get_recommendations(db: Session = Depends(get_db)):
    logs = db.query(models.ActivityLog).all()
    return carbon_engine.generate_recommendations(logs)


# --- Reduction Initiatives ---
@app.get("/initiatives", response_model=list[schemas.InitiativeResponse])
def list_initiatives(db: Session = Depends(get_db)):
    rows = db.query(models.ReductionInitiative).order_by(models.ReductionInitiative.id.desc()).all()
    return [
        schemas.InitiativeResponse(
            id=r.id,
            title=r.title,
            category=r.category,
            target_zone_id=r.target_zone_id,
            zone_name=r.target_zone.name if r.target_zone else "All Campus Zones",
            estimated_monthly_saving_kg=r.estimated_monthly_saving_kg,
            status=r.status,
        )
        for r in rows
    ]


@app.post("/initiatives", response_model=schemas.InitiativeResponse, status_code=201)
def create_initiative(payload: schemas.InitiativeCreate, db: Session = Depends(get_db)):
    zone_name = "All Campus Zones"
    if payload.target_zone_id is not None:
        zone = (
            db.query(models.CampusZone)
            .filter(models.CampusZone.id == payload.target_zone_id)
            .first()
        )
        if not zone:
            raise HTTPException(status_code=404, detail="Target zone not found.")
        zone_name = zone.name

    item = models.ReductionInitiative(
        title=payload.title.strip(),
        category=payload.category,
        target_zone_id=payload.target_zone_id,
        estimated_monthly_saving_kg=payload.estimated_monthly_saving_kg,
        status=payload.status,
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    return schemas.InitiativeResponse(
        id=item.id,
        title=item.title,
        category=item.category,
        target_zone_id=item.target_zone_id,
        zone_name=zone_name,
        estimated_monthly_saving_kg=item.estimated_monthly_saving_kg,
        status=item.status,
    )


@app.patch("/initiatives/{initiative_id}", response_model=schemas.InitiativeResponse)
def update_initiative_status(
    initiative_id: int,
    payload: schemas.InitiativeUpdate,
    db: Session = Depends(get_db),
):
    item = (
        db.query(models.ReductionInitiative)
        .filter(models.ReductionInitiative.id == initiative_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Initiative not found.")
    item.status = payload.status
    db.commit()
    db.refresh(item)

    return schemas.InitiativeResponse(
        id=item.id,
        title=item.title,
        category=item.category,
        target_zone_id=item.target_zone_id,
        zone_name=item.target_zone.name if item.target_zone else "All Campus Zones",
        estimated_monthly_saving_kg=item.estimated_monthly_saving_kg,
        status=item.status,
    )


@app.delete("/initiatives/{initiative_id}", status_code=204)
def delete_initiative(initiative_id: int, db: Session = Depends(get_db)):
    item = (
        db.query(models.ReductionInitiative)
        .filter(models.ReductionInitiative.id == initiative_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Initiative not found.")
    db.delete(item)
    db.commit()
    return None