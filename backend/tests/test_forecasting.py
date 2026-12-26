import numpy as np
import pytest
from app.services.forecasting import forecast_activity, rolling_origin_splits
from app.services.anomaly import detect_anomalies


def test_rolling_origin_no_time_leakage():
    splits = rolling_origin_splits(n=24, min_train=12, horizon=3)
    assert len(splits) > 0
    for tr_sl, te_sl in splits:
        assert tr_sl.stop <= te_sl.start, "Time leakage detected: train overlaps test"


@pytest.mark.parametrize("model_name", ["seasonal_naive", "lightgbm", "sarima"])
def test_forecasting_models_return_intervals_and_metrics(model_name):
    # 24 months of synthetic seasonal kWh data
    t = np.arange(24)
    series = (10000 + 1500 * np.sin(2 * np.pi * t / 12)).tolist()
    res = forecast_activity(series, model_name=model_name, horizon=3)
    assert len(res.predictions) == 3
    assert len(res.lower_90) == 3
    assert len(res.upper_90) == 3
    for lo, mid, hi in zip(res.lower_90, res.predictions, res.upper_90):
        assert lo <= mid <= hi
    assert res.cv_mae >= 0.0
    assert res.cv_mape >= 0.0


def test_anomaly_detection_flags_spike():
    series = [100.0] * 11 + [500.0]
    res = detect_anomalies(series, threshold=3.0)
    assert res[-1]["is_anomaly"] is True
    assert res[0]["is_anomaly"] is False
