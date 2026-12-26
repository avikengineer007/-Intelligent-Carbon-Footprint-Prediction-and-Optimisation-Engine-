import pytest
from app.services.optimiser import optimise_actions, trade_off_curve


def test_optimiser_never_exceeds_budget():
    for budget in [0.0, 5000.0, 20000.0, 50000.0, 100000.0]:
        res = optimise_actions(budget=budget)
        assert res["total_cost"] <= budget + 1e-6


def test_load_scheduling_zero_savings_without_time_varying_grid():
    # Budget 4000 can afford load_scheduling (4000) or ac_setpoint (1500).
    # Without time-varying grid intensity, load_scheduling has 0 carbon savings.
    res = optimise_actions(budget=4000.0, has_time_varying_grid_intensity=False)
    ids = [a["id"] for a in res["selected_actions"]]
    assert "load_scheduling" not in ids


def test_trade_off_curve_monotonic():
    curve = trade_off_curve(max_budget=80000.0, steps=5)
    assert len(curve) == 5
    avoided = [pt["tonnes_avoided"] for pt in curve]
    assert avoided == sorted(avoided)
