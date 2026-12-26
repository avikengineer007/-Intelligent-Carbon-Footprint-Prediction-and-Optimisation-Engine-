from datetime import date
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.models import Base, Building, ActivityRecord
from app.db.seed_factors import seed_emission_factors
from app.services.units import convert_to_canonical, UnitConversionError
from app.services.calculator import calculate_emission, aggregate_emissions
from app.services.ingestion import ingest_activity_rows


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    seed_emission_factors(db)
    yield db
    db.close()


def test_unit_conversions():
    val, unit = convert_to_canonical("electricity", 2.5, "MWh")
    assert val == pytest.approx(2500.0)
    assert unit == "kWh"

    val, unit = convert_to_canonical("vehicle_travel", 10.0, "miles")
    assert val == pytest.approx(16.09344)
    assert unit == "km"

    val, unit = convert_to_canonical("lpg", 0.5, "tonne")
    assert val == pytest.approx(500.0)
    assert unit == "kg"


def test_invalid_unit_or_negative_value():
    with pytest.raises(UnitConversionError):
        convert_to_canonical("electricity", -10, "kWh")
    with pytest.raises(UnitConversionError):
        convert_to_canonical("electricity", 10, "liters")


def test_hand_checked_emission_calculation(db_session):
    # 1000 kWh * 0.727 kg CO2/kWh (CEA v20.0) = 727.0 kg CO2e
    kg, unc = calculate_emission(1000.0, 0.727, 5.0)
    assert kg == pytest.approx(727.0)
    assert unc == pytest.approx(36.35)

    # 100 L diesel * 2.68 kg CO2e/L (IPCC) = 268.0 kg CO2e
    kg_d, _ = calculate_emission(100.0, 2.68, 3.0)
    assert kg_d == pytest.approx(268.0)


def test_aggregation_by_scope_and_month(db_session):
    res = ingest_activity_rows(
        db_session,
        [
            {
                "building": "HQ-Bengaluru",
                "category": "electricity",
                "value": 1.0,
                "unit": "MWh",
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
            },
            {
                "building": "HQ-Bengaluru",
                "category": "diesel",
                "value": 100.0,
                "unit": "L",
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
            },
        ],
    )
    assert res["inserted"] == 2
    assert res["errors"] == []

    agg = aggregate_emissions(db_session)
    # 1000 * 0.727 + 100 * 2.68 = 727 + 268 = 995.0 kg CO2e
    assert agg["total_kg_co2e"] == pytest.approx(995.0)
    assert agg["by_scope"]["Scope 1"] == pytest.approx(268.0)
    assert agg["by_scope"]["Scope 2"] == pytest.approx(727.0)
    assert agg["by_month"]["2025-01"] == pytest.approx(995.0)
