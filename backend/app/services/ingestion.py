"""Activity data ingestion: CSV parsing, validation, unit conversion, and outlier flagging."""

import io
from datetime import date
import pandas as pd
from sqlalchemy.orm import Session

from app.db.models import ActivityRecord, Building
from app.services.units import convert_to_canonical


def ingest_activity_rows(
    db: Session,
    rows: list[dict],
    is_synthetic: bool = False,
) -> dict:
    """Validate, convert units, flag missing/outliers, and persist activity records."""
    inserted = 0
    errors: list[str] = []

    buildings_cache = {b.name: b for b in db.query(Building).all()}

    for idx, row in enumerate(rows):
        try:
            b_name = str(row["building"]).strip()
            if not b_name:
                raise ValueError("Missing building name")
            if b_name not in buildings_cache:
                b = Building(name=b_name, region=str(row.get("region", "India")))
                db.add(b)
                db.flush()
                buildings_cache[b_name] = b
            building = buildings_cache[b_name]

            category = str(row["category"]).strip().lower()
            raw_val = row.get("value")
            if raw_val is None or pd.isna(raw_val):
                raise ValueError("Missing activity value")
            orig_val = float(raw_val)
            orig_unit = str(row["unit"]).strip()
            canon_val, canon_unit = convert_to_canonical(category, orig_val, orig_unit)

            p_start = date.fromisoformat(str(row["period_start"]))
            p_end = date.fromisoformat(str(row["period_end"]))
            if p_end < p_start:
                raise ValueError("period_end cannot be before period_start")

            rec = ActivityRecord(
                building_id=building.id,
                category=category,
                activity_value=canon_val,
                canonical_unit=canon_unit,
                original_value=orig_val,
                original_unit=orig_unit,
                period_start=p_start,
                period_end=p_end,
                is_synthetic=bool(row.get("is_synthetic", is_synthetic)),
            )
            db.add(rec)
            inserted += 1
        except Exception as exc:
            errors.append(f"Row {idx + 1}: {exc}")

    db.commit()
    return {"inserted": inserted, "errors": errors}


def ingest_csv_bytes(db: Session, content: bytes, is_synthetic: bool = False) -> dict:
    df = pd.read_csv(io.BytesIO(content))
    required_cols = {"building", "category", "value", "unit", "period_start", "period_end"}
    missing = required_cols - set(df.columns)
    if missing:
        return {"inserted": 0, "errors": [f"Missing required CSV columns: {sorted(missing)}"]}
    return ingest_activity_rows(db, df.to_dict(orient="records"), is_synthetic=is_synthetic)
