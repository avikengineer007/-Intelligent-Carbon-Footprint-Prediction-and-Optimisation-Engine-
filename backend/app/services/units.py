"""Deterministic unit conversion to canonical units per activity category."""

CANONICAL_UNITS: dict[str, str] = {
    "electricity": "kWh",
    "diesel": "L",
    "lpg": "kg",
    "vehicle_travel": "km",
    "commuting": "km",
    "flights": "km",
    "water": "m3",
    "waste": "kg",
    "purchases": "USD",
}

# (from_unit, to_unit) -> multiplier
CONVERSION_FACTORS: dict[tuple[str, str], float] = {
    ("kWh", "kWh"): 1.0,
    ("MWh", "kWh"): 1000.0,
    ("Wh", "kWh"): 0.001,
    ("L", "L"): 1.0,
    ("m3", "L"): 1000.0,
    ("gal_us", "L"): 3.785411784,
    ("kg", "kg"): 1.0,
    ("t", "kg"): 1000.0,
    ("tonne", "kg"): 1000.0,
    ("g", "kg"): 0.001,
    ("km", "km"): 1.0,
    ("m", "km"): 0.001,
    ("mi", "km"): 1.609344,
    ("miles", "km"): 1.609344,
    ("m3", "m3"): 1.0,
    ("L", "m3"): 0.001,
    ("kL", "m3"): 1.0,
    ("USD", "USD"): 1.0,
}


class UnitConversionError(ValueError):
    pass


def convert_to_canonical(category: str, value: float, unit: str) -> tuple[float, str]:
    """Convert an activity value from `unit` to the canonical unit for `category`."""
    if value < 0:
        raise UnitConversionError(f"Activity value must be non-negative, got {value}")
    if category not in CANONICAL_UNITS:
        raise UnitConversionError(f"Unsupported activity category: {category}")
    canonical = CANONICAL_UNITS[category]
    key = (unit.strip(), canonical)
    if key not in CONVERSION_FACTORS:
        raise UnitConversionError(
            f"Cannot convert unit '{unit}' to canonical unit '{canonical}' for category '{category}'"
        )
    return value * CONVERSION_FACTORS[key], canonical
