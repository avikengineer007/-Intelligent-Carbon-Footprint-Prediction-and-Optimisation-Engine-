"""MILP Optimiser (SciPy HiGHS MILP) for carbon reduction actions under budget, capacity, and comfort constraints."""

from dataclasses import dataclass
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds


@dataclass
class ReductionAction:
    id: str
    name: str
    capex: float
    annual_co2e_reduction_tonnes: float
    category: str
    comfort_impact: float = 0.0
    capacity_used: float = 0.0


DEFAULT_ACTIONS = [
    ReductionAction(
        id="led_retrofit",
        name="LED Lighting Retrofit",
        capex=12000.0,
        annual_co2e_reduction_tonnes=18.5,
        category="electricity",
        comfort_impact=0.0,
    ),
    ReductionAction(
        id="ac_setpoint",
        name="AC Setpoint Optimisation (+1.5°C)",
        capex=1500.0,
        annual_co2e_reduction_tonnes=12.0,
        category="electricity",
        comfort_impact=3.0,
    ),
    ReductionAction(
        id="solar_pv",
        name="Rooftop Solar PV (50 kWp)",
        capex=45000.0,
        annual_co2e_reduction_tonnes=52.0,
        category="electricity",
        capacity_used=350.0,
    ),
    ReductionAction(
        id="load_scheduling",
        name="Peak-to-Off-Peak Load Scheduling",
        capex=4000.0,
        annual_co2e_reduction_tonnes=8.0,
        category="electricity",
        comfort_impact=1.0,
    ),
    ReductionAction(
        id="shared_transport",
        name="Shared Employee Shuttle",
        capex=15000.0,
        annual_co2e_reduction_tonnes=22.0,
        category="commuting",
        comfort_impact=1.5,
    ),
]


def optimise_actions(
    budget: float,
    baseline_electricity_tonnes: float = 100.0,
    max_roof_sqm: float = 500.0,
    max_comfort_impact: float = 5.0,
    has_time_varying_grid_intensity: bool = False,
    actions: list[ReductionAction] | None = None,
) -> dict:
    """Solve MILP to maximize CO2e avoided within budget, capacity, comfort, and non-double-counting limits."""
    catalog = actions or DEFAULT_ACTIONS
    n = len(catalog)

    effective_reduction = np.array(
        [
            0.0 if (a.id == "load_scheduling" and not has_time_varying_grid_intensity) else a.annual_co2e_reduction_tonnes
            for a in catalog
        ],
        dtype=float,
    )

    # Minimize negative reduction (maximize reduction)
    c = -effective_reduction

    A = np.array(
        [
            [a.capex for a in catalog],
            [a.capacity_used for a in catalog],
            [a.comfort_impact for a in catalog],
            [effective_reduction[i] if a.category == "electricity" else 0.0 for i, a in enumerate(catalog)],
        ],
        dtype=float,
    )
    ub = np.array([budget, max_roof_sqm, max_comfort_impact, baseline_electricity_tonnes], dtype=float)
    lb = np.full(4, -np.inf)

    res = milp(
        c=c,
        integrality=np.ones(n, dtype=int),
        bounds=Bounds(lb=np.zeros(n), ub=np.ones(n)),
        constraints=LinearConstraint(A, lb, ub),
    )

    selected = []
    total_cost = 0.0
    total_avoided = 0.0
    if res.success and res.x is not None:
        for i, a in enumerate(catalog):
            if res.x[i] > 0.5:
                red = float(effective_reduction[i])
                total_cost += a.capex
                total_avoided += red
                selected.append(
                    {
                        "id": a.id,
                        "name": a.name,
                        "capex": a.capex,
                        "tonnes_avoided": red,
                        "cost_per_tonne_avoided": round(a.capex / red, 2) if red > 0 else None,
                    }
                )

    return {
        "status": "Optimal" if res.success else "Infeasible",
        "budget": budget,
        "total_cost": round(total_cost, 2),
        "total_tonnes_avoided": round(total_avoided, 4),
        "cost_per_tonne_avoided": round(total_cost / total_avoided, 2) if total_avoided > 0 else None,
        "has_time_varying_grid_intensity": has_time_varying_grid_intensity,
        "selected_actions": selected,
    }


def trade_off_curve(
    max_budget: float,
    steps: int = 6,
    baseline_electricity_tonnes: float = 100.0,
    has_time_varying_grid_intensity: bool = False,
) -> list[dict]:
    """Generate cost vs. emissions avoided trade-off curve across budget levels."""
    budgets = [round(max_budget * i / max(1, steps - 1), 2) for i in range(steps)]
    curve = []
    for b in budgets:
        res = optimise_actions(
            budget=b,
            baseline_electricity_tonnes=baseline_electricity_tonnes,
            has_time_varying_grid_intensity=has_time_varying_grid_intensity,
        )
        curve.append(
            {
                "budget": b,
                "total_cost": res["total_cost"],
                "tonnes_avoided": res["total_tonnes_avoided"],
            }
        )
    return curve
