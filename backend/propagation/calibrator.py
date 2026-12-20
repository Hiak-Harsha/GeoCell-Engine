import math

import numpy as np

from backend.geospatial.coordinates import geodesic_distance_m
from backend.propagation.path_loss import PathLossParams


def calibrate_path_loss_exponent(
    tower_lat: float,
    tower_lon: float,
    samples: list[tuple[float, float, float]],
    *,
    reference_distance_m: float = 100.0,
) -> PathLossParams:
    """
    Fit local log-distance path-loss parameters (RSRP_d0, n) from paired
    (true_lat, true_lon, observed_rsrp_dbm) observations.
    """
    if len(samples) < 3:
        raise ValueError("At least 3 paired GNSS+RSRP samples are required for calibration.")

    x_vals: list[float] = []
    y_vals: list[float] = []
    for lat, lon, rsrp in samples:
        dist = max(10.0, geodesic_distance_m(tower_lat, tower_lon, lat, lon))
        x_vals.append(-10.0 * math.log10(dist / reference_distance_m))
        y_vals.append(float(rsrp))

    x_arr = np.asarray(x_vals, dtype=float)
    y_arr = np.asarray(y_vals, dtype=float)

    if np.std(x_arr) < 1e-6:
        return PathLossParams(
            reference_distance_m=reference_distance_m,
            reference_rsrp_dbm=float(np.mean(y_arr)),
            path_loss_exponent=3.2,
        )

    slope, intercept = np.polyfit(x_arr, y_arr, 1)
    # Clamp exponent to physically plausible cellular range [1.8, 6.0]
    n_clamped = float(max(1.8, min(6.0, slope)))
    return PathLossParams(
        reference_distance_m=reference_distance_m,
        reference_rsrp_dbm=float(intercept),
        path_loss_exponent=n_clamped,
    )
