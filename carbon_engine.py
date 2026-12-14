from sqlalchemy.orm import Session
from . import models

# Default emission factors (kg CO2e per unit)
DEFAULT_FACTORS = {
    ("electricity", "kWh"): 0.82,     # Grid electricity baseline (kg CO2e / kWh)
    ("transport", "km"): 0.14,       # Average campus shuttle / vehicle travel (kg CO2e / km)
    ("water", "liters"): 0.0003,     # Water supply & pumping (kg CO2e / liter)
    ("waste", "kg"): 0.52,           # Solid waste processing baseline (kg CO2e / kg)
}


def seed_default_factors(db: Session) -> None:
    """Populate emission_factors table if empty."""
    if db.query(models.EmissionFactor).count() > 0:
        return

    for (category, unit), factor_val in DEFAULT_FACTORS.items():
        db.add(
            models.EmissionFactor(
                category=category,
                unit=unit,
                kg_co2e_per_unit=factor_val,
            )
        )
    db.commit()


def seed_default_zones(db: Session) -> None:
    """Populate starter campus zones if empty."""
    if db.query(models.CampusZone).count() > 0:
        return

    starter_zones = [
        {"name": "Academic Block A", "zone_type": "Academic", "target_reduction_pct": 15.0},
        {"name": "Central Labs", "zone_type": "Laboratory", "target_reduction_pct": 20.0},
        {"name": "Student Hostel", "zone_type": "Hostel", "target_reduction_pct": 15.0},
        {"name": "Campus Canteen", "zone_type": "Canteen", "target_reduction_pct": 18.0},
    ]
    for z in starter_zones:
        db.add(models.CampusZone(**z))
    db.commit()


def calculate_co2e_kg(db: Session, category: str, unit: str, quantity: float) -> float:
    """Look up emission factor in DB (with fallback to DEFAULT_FACTORS) and compute kg CO2e."""
    factor_row = (
        db.query(models.EmissionFactor)
        .filter(
            models.EmissionFactor.category == category.lower(),
            models.EmissionFactor.unit == unit,
        )
        .first()
    )
    rate = (
        factor_row.kg_co2e_per_unit
        if factor_row
        else DEFAULT_FACTORS.get((category.lower(), unit), 0.5)
    )
    return round(quantity * rate, 2)


def generate_recommendations(logs: list[models.ActivityLog]) -> list[dict]:
    """Generate practical carbon reduction tips based on highest-emitting categories."""
    if not logs:
        return [
            {
                "category": "general",
                "priority": "Info",
                "title": "Start Logging Monthly Campus Usage",
                "action": "Add electricity, transport, water, and waste entries to see tailored hotspot recommendations.",
                "potential_saving_hint": "Establishes baseline emissions across blocks",
            }
        ]

    totals_by_cat: dict[str, float] = {}
    for entry in logs:
        totals_by_cat[entry.category] = totals_by_cat.get(entry.category, 0.0) + entry.co2e_kg

    ranked = sorted(totals_by_cat.items(), key=lambda x: x[1], reverse=True)
    tips_bank = {
        "electricity": {
            "title": "Schedule AC & Lab Equipment Auto-Shutdown",
            "action": "Enforce off-hours power-down schedules for empty classrooms, labs, and corridor lighting.",
            "potential_saving_hint": "Can cut electricity CO2e by ~10–18%",
        },
        "transport": {
            "title": "Optimize Campus Shuttles & Carpooling",
            "action": "Consolidate off-peak bus routes and encourage shared commutes during class hours.",
            "potential_saving_hint": "Can cut transport CO2e by ~12–20%",
        },
        "waste": {
            "title": "Expand Source Segregation & Composting",
            "action": "Separate wet canteen/garden waste for composting and route recyclables away from landfill.",
            "potential_saving_hint": "Can cut waste CO2e by ~15–25%",
        },
        "water": {
            "title": "Fix Leaks & Install Low-Flow Aerators",
            "action": "Audit hostels, washrooms, and overhead tanks for running taps, leaks, and pump scheduling.",
            "potential_saving_hint": "Can cut water-related CO2e by ~8–15%",
        },
    }

    recommendations = []
    for idx, (cat, co2_val) in enumerate(ranked):
        base = tips_bank.get(
            cat,
            {
                "title": f"Audit {cat.title()} Consumption",
                "action": "Review high-usage periods and set monthly reduction targets.",
                "potential_saving_hint": "Targeted reduction opportunity",
            },
        )
        recommendations.append(
            {
                "category": cat,
                "priority": "High" if idx == 0 else ("Medium" if idx == 1 else "Low"),
                "current_co2e_kg": round(co2_val, 2),
                "title": base["title"],
                "action": base["action"],
                "potential_saving_hint": base["potential_saving_hint"],
            }
        )

    return recommendations