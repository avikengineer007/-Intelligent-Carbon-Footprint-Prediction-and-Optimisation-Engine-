"""Activity-only forecasting: seasonal-naive, LightGBM, and SARIMA with rolling-origin validation."""

from dataclasses import dataclass
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error


@dataclass
class ForecastOutput:
    model_name: str
    horizon: int
    predictions: list[float]
    lower_90: list[float]
    upper_90: list[float]
    cv_mae: float
    cv_mape: float


def _mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    mask = y_true != 0
    if not np.any(mask):
        return 0.0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100.0)


def rolling_origin_splits(n: int, min_train: int = 12, horizon: int = 3) -> list[tuple[slice, slice]]:
    """Generate strictly causal rolling-origin (train_slice, test_slice) pairs with zero time leakage."""
    splits = []
    for train_end in range(min_train, n - horizon + 1, horizon):
        splits.append((slice(0, train_end), slice(train_end, train_end + horizon)))
    return splits


def _predict_seasonal_naive(train: np.ndarray, horizon: int, season_len: int = 12) -> np.ndarray:
    if len(train) < season_len:
        return np.repeat(train[-1], horizon)
    return np.array([train[-season_len + (i % season_len)] for i in range(horizon)], dtype=float)


def _predict_lightgbm(train: np.ndarray, horizon: int) -> np.ndarray:
    import lightgbm as lgb

    if len(train) < 6:
        return np.repeat(train[-1], horizon)

    lags = min(6, len(train) - 1)
    X, y = [], []
    for i in range(lags, len(train)):
        X.append(list(train[i - lags : i]) + [i % 12])
        y.append(train[i])
    X_arr, y_arr = np.array(X), np.array(y)

    model = lgb.LGBMRegressor(n_estimators=50, learning_rate=0.1, verbose=-1, random_state=42)
    model.fit(X_arr, y_arr)

    history = list(train)
    preds = []
    for step in range(horizon):
        idx = len(train) + step
        feat = np.array([history[-lags:] + [idx % 12]])
        p = float(max(0.0, model.predict(feat)[0]))
        preds.append(p)
        history.append(p)
    return np.array(preds)


def _predict_sarima(train: np.ndarray, horizon: int) -> np.ndarray:
    from statsmodels.tsa.statespace.sarimax import SARIMAX

    if len(train) < 14:
        return _predict_seasonal_naive(train, horizon)
    try:
        model = SARIMAX(train, order=(1, 0, 1), seasonal_order=(1, 0, 0, 12), enforce_stationarity=False, enforce_invertibility=False)
        res = model.fit(disp=False)
        fc = res.forecast(steps=horizon)
        return np.maximum(0.0, np.asarray(fc, dtype=float))
    except Exception:
        return _predict_seasonal_naive(train, horizon)


def forecast_activity(series: list[float], model_name: str = "seasonal_naive", horizon: int = 3) -> ForecastOutput:
    """Forecast activity values (never emissions) with rolling-origin CV and 90% prediction intervals."""
    arr = np.asarray(series, dtype=float)
    if len(arr) < 4:
        raise ValueError("Need at least 4 historical points to forecast")

    predictors = {
        "seasonal_naive": _predict_seasonal_naive,
        "lightgbm": _predict_lightgbm,
        "sarima": _predict_sarima,
    }
    if model_name not in predictors:
        raise ValueError(f"Unknown model '{model_name}'. Choose from {list(predictors)}")
    fn = predictors[model_name]

    min_train = max(4, min(12, len(arr) - horizon))
    splits = rolling_origin_splits(len(arr), min_train=min_train, horizon=min(horizon, len(arr) - min_train))

    all_true, all_pred, residuals = [], [], []
    for tr_sl, te_sl in splits:
        tr, te = arr[tr_sl], arr[te_sl]
        pr = fn(tr, len(te))
        all_true.extend(te)
        all_pred.extend(pr)
        residuals.extend(te - pr)

    cv_mae = float(mean_absolute_error(all_true, all_pred)) if all_true else 0.0
    cv_mape = _mape(np.array(all_true), np.array(all_pred)) if all_true else 0.0
    resid_std = float(np.std(residuals)) if len(residuals) > 1 else float(np.std(arr) * 0.1)

    future = fn(arr, horizon)
    margin = 1.645 * resid_std
    lower = [round(max(0.0, float(v - margin)), 2) for v in future]
    upper = [round(float(v + margin), 2) for v in future]

    return ForecastOutput(
        model_name=model_name,
        horizon=horizon,
        predictions=[round(float(v), 2) for v in future],
        lower_90=lower,
        upper_90=upper,
        cv_mae=round(cv_mae, 4),
        cv_mape=round(cv_mape, 4),
    )
