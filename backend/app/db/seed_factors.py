"""Seed verified emission factors into the versioned emission_factors table."""

from sqlalchemy.orm import Session
from app.db.models import EmissionFactor

VERIFIED_FACTORS = [
    {
        "category": "electricity",
        "scope": 2,
        "scope3_category": None,
        "factor_value": 0.727,  # 0.727 tCO2/MWh = 0.727 kg CO2/kWh
        "uncertainty_pct": 5.0,
        "unit": "kWh",
        "source": "CEA CO2 Baseline Database for the Indian Power Sector (v20.0, FY 2023-24)",
        "year": 2024,
        "region": "India",
        "version": "v20.0",
    },
    {
        "category": "diesel",
        "scope": 1,
        "scope3_category": None,
        "factor_value": 2.68,  # kg CO2e / L (IPCC 2006 / 2019 Refinement)
        "uncertainty_pct": 3.0,
        "unit": "L",
        "source": "IPCC 2006 Guidelines / 2019 Refinement (Stationary Combustion)",
        "year": 2019,
        "region": "Global",
        "version": "2019-R",
    },
    {
        "category": "lpg",
        "scope": 1,
        "scope3_category": None,
        "factor_value": 2.98,  # kg CO2e / kg (IPCC 2006 / 2019 Refinement)
        "uncertainty_pct": 3.0,
        "unit": "kg",
        "source": "IPCC 2006 Guidelines / 2019 Refinement (Stationary Combustion)",
        "year": 2019,
        "region": "Global",
        "version": "2019-R",
    },
    {
        "category": "vehicle_travel",
        "scope": 1,
        "scope3_category": None,
        "factor_value": 0.168,  # kg CO2e / km (average passenger car)
        "uncertainty_pct": 7.0,
        "unit": "km",
        "source": "UK Government GHG Conversion Factors (DESNZ/DEFRA) - non-Indian",
        "year": 2024,
        "region": "UK (non-Indian)",
        "version": "2024.1",
    },
    {
        "category": "commuting",
        "scope": 3,
        "scope3_category": "Cat 7: Employee Commuting",
        "factor_value": 0.105,  # kg CO2e / km
        "uncertainty_pct": 10.0,
        "unit": "km",
        "source": "UK Government GHG Conversion Factors (DESNZ/DEFRA) - non-Indian",
        "year": 2024,
        "region": "UK (non-Indian)",
        "version": "2024.1",
    },
    {
        "category": "flights",
        "scope": 3,
        "scope3_category": "Cat 6: Business Travel",
        "factor_value": 0.156,  # kg CO2e / passenger-km (short/medium haul avg)
        "uncertainty_pct": 12.0,
        "unit": "km",
        "source": "UK Government GHG Conversion Factors (DESNZ/DEFRA) - non-Indian",
        "year": 2024,
        "region": "UK (non-Indian)",
        "version": "2024.1",
    },
    {
        "category": "water",
        "scope": 3,
        "scope3_category": "Cat 1: Purchased Goods & Services (Water)",
        "factor_value": 0.149,  # kg CO2e / m3 (supply)
        "uncertainty_pct": 10.0,
        "unit": "m3",
        "source": "UK Government GHG Conversion Factors (DESNZ/DEFRA) - non-Indian",
        "year": 2024,
        "region": "UK (non-Indian)",
        "version": "2024.1",
    },
    {
        "category": "waste",
        "scope": 3,
        "scope3_category": "Cat 5: Waste Generated in Operations",
        "factor_value": 0.45,  # kg CO2e / kg (mixed commercial/landfill avg)
        "uncertainty_pct": 15.0,
        "unit": "kg",
        "source": "UK Government GHG Conversion Factors (DESNZ/DEFRA) - non-Indian",
        "year": 2024,
        "region": "UK (non-Indian)",
        "version": "2024.1",
    },
    {
        "category": "purchases",
        "scope": 3,
        "scope3_category": "Cat 1: Purchased Goods & Services",
        "factor_value": 0.32,  # kg CO2e / USD (spend-based)
        "uncertainty_pct": 20.0,
        "unit": "USD",
        "source": "UK Government GHG Conversion Factors (DESNZ/DEFRA) - non-Indian",
        "year": 2024,
        "region": "UK (non-Indian)",
        "version": "2024.1",
    },
]


def seed_emission_factors(db: Session) -> int:
    if db.query(EmissionFactor).count() > 0:
        return 0
    for item in VERIFIED_FACTORS:
        db.add(EmissionFactor(**item, is_active=True))
    db.commit()
    return len(VERIFIED_FACTORS)
