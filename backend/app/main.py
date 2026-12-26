from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import require_role, record_audit
from app.db.models import Base, EmissionFactor, ActivityRecord, AuditLog
from app.db.session import engine, get_db, SessionLocal
from app.db.seed_factors import seed_emission_factors
from app.services.calculator import aggregate_emissions
from app.services.ingestion import ingest_activity_rows, ingest_csv_bytes
from app.services.forecasting import forecast_activity
from app.services.anomaly import detect_anomalies
from app.services.optimiser import optimise_actions, trade_off_curve


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_emission_factors(db)
    finally:
        db.close()
    yield


app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ManualActivityIn(BaseModel):
    building: str = Field(..., min_length=1)
    category: str
    value: float = Field(..., ge=0)
    unit: str
    period_start: str
    period_end: str
    is_synthetic: bool = False


class ForecastRequest(BaseModel):
    series: list[float]
    model_name: str = "seasonal_naive"
    horizon: int = Field(default=3, ge=1, le=24)


class OptimiseRequest(BaseModel):
    budget: float = Field(..., ge=0)
    baseline_electricity_tonnes: float = Field(default=100.0, gt=0)
    max_roof_sqm: float = Field(default=500.0, ge=0)
    max_comfort_impact: float = Field(default=5.0, ge=0)
    has_time_varying_grid_intensity: bool = False


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/factors")
def list_factors(db: Session = Depends(get_db)):
    factors = db.query(EmissionFactor).filter(EmissionFactor.is_active.is_(True)).all()
    return [
        {
            "id": f.id,
            "category": f.category,
            "scope": f.scope,
            "scope3_category": f.scope3_category,
            "factor_value": f.factor_value,
            "uncertainty_pct": f.uncertainty_pct,
            "unit": f.unit,
            "source": f.source,
            "year": f.year,
            "region": f.region,
            "version": f.version,
        }
        for f in factors
    ]


@app.post("/api/activity/manual")
def add_manual_activity(
    payload: ManualActivityIn,
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("admin", "analyst")),
):
    res = ingest_activity_rows(db, [payload.model_dump()], is_synthetic=payload.is_synthetic)
    record_audit(db, user["actor"], user["role"], "INGEST_MANUAL", "activity_record", "manual", str(payload.model_dump()))
    return res


@app.post("/api/activity/upload-csv")
async def upload_csv(
    file: UploadFile = File(...),
    is_synthetic: bool = False,
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("admin", "analyst")),
):
    content = await file.read()
    res = ingest_csv_bytes(db, content, is_synthetic=is_synthetic)
    record_audit(db, user["actor"], user["role"], "INGEST_CSV", "activity_record", file.filename or "upload.csv", f"inserted={res['inserted']}")
    return res


@app.get("/api/emissions/summary")
def emissions_summary(db: Session = Depends(get_db)):
    return aggregate_emissions(db)


@app.post("/api/forecast")
def run_forecast(req: ForecastRequest):
    out = forecast_activity(req.series, model_name=req.model_name, horizon=req.horizon)
    return out.__dict__


@app.post("/api/anomalies")
def run_anomalies(series: list[float], threshold: float = 3.0):
    return {"results": detect_anomalies(series, threshold=threshold)}


@app.post("/api/optimise")
def run_optimise(req: OptimiseRequest):
    res = optimise_actions(
        budget=req.budget,
        baseline_electricity_tonnes=req.baseline_electricity_tonnes,
        max_roof_sqm=req.max_roof_sqm,
        max_comfort_impact=req.max_comfort_impact,
        has_time_varying_grid_intensity=req.has_time_varying_grid_intensity,
    )
    curve = trade_off_curve(
        max_budget=max(req.budget * 1.5, 50000.0),
        steps=6,
        baseline_electricity_tonnes=req.baseline_electricity_tonnes,
        has_time_varying_grid_intensity=req.has_time_varying_grid_intensity,
    )
    return {**res, "trade_off_curve": curve}


@app.get("/api/audit-logs")
def get_audit_logs(
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("admin", "analyst")),
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()
    return [
        {
            "id": l.id,
            "actor": l.actor,
            "role": l.role,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "details": l.details,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]


@app.get("/api/reports/export")
def export_report(db: Session = Depends(get_db)):
    summary = aggregate_emissions(db)
    factors = list_factors(db)
    return {
        "summary": summary,
        "factors_used": factors,
        "assumptions": {
            "calculation_method": "Deterministic: emissions = activity_data * emission_factor",
            "ml_usage": "ML is used exclusively for activity forecasting, never for emission calculation.",
            "scope3_included": ["Cat 1 (Purchased goods & water)", "Cat 5 (Waste)", "Cat 6 (Flights)", "Cat 7 (Commuting)"],
            "scope3_excluded": ["Cat 2", "Cat 3", "Cat 4", "Cat 8", "Cat 9", "Cat 10", "Cat 11", "Cat 12", "Cat 13", "Cat 14", "Cat 15"],
            "load_shifting_rule": "Carbon savings from load scheduling are 0 unless time-varying grid intensity data is provided.",
        },
    }
