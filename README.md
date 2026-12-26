# Intelligent Carbon Footprint Prediction and Optimisation Engine

A full-stack system that calculates an organisation's GHG emissions deterministically (`activity × emission_factor`), forecasts future activity using ML, detects consumption anomalies, and recommends optimal reduction actions under budget, capacity, and comfort constraints.

## Verified Factor Sources
- **Indian Grid Electricity (Scope 2):** CEA CO2 Baseline Database for the Indian Power Sector, **v20.0** (FY 2023–24, `0.727 kg CO2/kWh`).
- **Stationary Combustion (Scope 1):** IPCC 2006 Guidelines / 2019 Refinement (Diesel, LPG).
- **Other Scope 1 & 3 Activities:** UK Government GHG Conversion Factors (DESNZ/DEFRA, 2024), explicitly labelled `UK (non-Indian)`.

## Scope 3 Coverage
- **Included:** Cat 1 (Purchased goods & water), Cat 5 (Waste), Cat 6 (Flights), Cat 7 (Employee commuting).
- **Excluded:** Cat 2, 3, 4, 8, 9, 10, 11, 12, 13, 14, 15.

## Running Locally
```bash
# Backend tests
PYTHONPATH=backend pytest backend/tests -v

# Start with Docker Compose
docker compose up --build
```
