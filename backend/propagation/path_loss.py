import math
from dataclasses import dataclass


@dataclass(frozen=True)
class PathLossParams:
    """Calibrated log-distance path-loss parameters for a cell or environment."""

    reference_distance_m: float = 100.0
    reference_rsrp_dbm: float = -75.0
    path_loss_exponent: float = 3.2


def rsrp_to_distance_m(rsrp_dbm: float, params: PathLossParams) -> float:
    """
    Estimate distance (m) from RSRP using a calibrated log-distance model:
    RSRP(d) = RSRP(d0) - 10 * n * log10(d / d0)
    Clamped to [10 m, 35000 m] to prevent physically impossible values.
    """
    if params.path_loss_exponent <= 0:
        raise ValueError("path_loss_exponent must be positive.")
    exponent = (params.reference_rsrp_dbm - rsrp_dbm) / (10.0 * params.path_loss_exponent)
    raw_dist = params.reference_distance_m * (10.0**exponent)
    return float(max(10.0, min(35000.0, raw_dist)))


def distance_to_rsrp_dbm(distance_m: float, params: PathLossParams) -> float:
    """Forward log-distance RSRP model for testing and calibration."""
    if distance_m <= 0:
        raise ValueError("distance_m must be positive.")
    return float(
        params.reference_rsrp_dbm
        - 10.0 * params.path_loss_exponent * math.log10(distance_m / params.reference_distance_m)
    )
