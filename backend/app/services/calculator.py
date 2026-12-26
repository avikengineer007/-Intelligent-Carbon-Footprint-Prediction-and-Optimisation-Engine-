"""Deterministic emissions calculator: emissions = activity_data * emission_factor."""

from collections import defaultdict
from dataclasses import dataclass
from sqlalchemy.orm import Session
from app.db.models import ActivityRecord, EmissionFactor


@dataclass
class EmissionResult:
    kg_co2e: float
    uncertainty_kg_co2e: float
    scope: int
    category: str
    building_id: int
    month: str


def calculate_emission(activity_value: float, factor_value: float, uncertainty_pct: float) -> tuple[float, float]:
    """Deterministic multiplication: emissions = activity * factor."""
    kg = activity_value * factor_value
    unc = kg * (uncertainty_pct / 100.0)
    return kg, unc


def aggregate_emissions(db: Session) -> dict:
    """Aggregate emissions by scope, source (category), building, and month."""
    factors = {
        f.category: f
        for f in db.query(EmissionFactor).filter(EmissionFactor.is_active.is_(True)).all()
    }
    records = db.query(ActivityRecord).all()

    by_scope: dict[int, float] = defaultdict(float)
    by_category: dict[str, float] = defaultdict(float)
    by_building: dict[int, float] = defaultdict(float)
    by_month: dict[str, float] = defaultdict(float)
    total_kg = 0.0
    total_unc_sq = 0.0

    for rec in records:
        factor = factors.get(rec.category)
        if not factor:
            continue
        kg, unc = calculate_emission(rec.activity_value, factor.factor_value, factor.uncertainty_pct)
        month_key = rec.period_start.strftime("%Y-%m")
        by_scope[factor.scope] += kg
        by_category[rec.category] += kg
        by_building[rec.building_id] += kg
        by_month[month_key] += kg
        total_kg += kg
        total_unc_sq += unc ** 2

    return {
        "total_kg_co2e": round(total_kg, 4),
        "total_tonnes_co2e": round(total_kg / 1000.0, 4),
        "uncertainty_kg_co2e": round(total_unc_sq ** 0.5, 4),
        "by_scope": {f"Scope {k}": round(v, 4) for k, v in sorted(by_scope.items())},
        "by_category": {k: round(v, 4) for k, v in sorted(by_category.items())},
        "by_building": {str(k): round(v, 4) for k, v in sorted(by_building.items())},
        "by_month": {k: round(v, 4) for k, v in sorted(by_month.items())},
    }
