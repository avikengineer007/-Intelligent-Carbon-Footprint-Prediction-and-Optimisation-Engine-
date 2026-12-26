"""Anomaly detection for unusual activity consumption using robust MAD z-scores."""

import numpy as np


def detect_anomalies(values: list[float], threshold: float = 3.0) -> list[dict]:
    """Flag unusual consumption points using Median Absolute Deviation (MAD)."""
    if not values:
        return []
    arr = np.asarray(values, dtype=float)
    median = float(np.median(arr))
    mad = float(np.median(np.abs(arr - median)))
    scale = 1.4826 * mad if mad > 1e-9 else float(np.std(arr))

    results = []
    for idx, val in enumerate(arr):
        score = abs(float(val) - median) / scale if scale > 1e-9 else 0.0
        results.append(
            {
                "index": idx,
                "value": float(val),
                "anomaly_score": round(score, 4),
                "is_anomaly": bool(score > threshold),
            }
        )
    return results
