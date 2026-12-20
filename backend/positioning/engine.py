from dataclasses import dataclass, field
from datetime import UTC, datetime

import numpy as np
from scipy.optimize import least_squares

from backend.geospatial.coordinates import LocalUTMProjector
from backend.propagation.path_loss import PathLossParams, rsrp_to_distance_m

ALGORITHM_VERSION = "0.1.0"


@dataclass(frozen=True)
class CellObservation:
    """Single cell observation paired with known cell-site coordinates."""

    cell_id: str
    tower_lat: float
    tower_lon: float
    rsrp_dbm: float | None = None
    distance_m: float | None = None
    weight: float = 1.0
    is_serving: bool = False


@dataclass
class PositionEstimate:
    """Common output contract for all positioning algorithms."""

    status: str  # "completed" | "failed"
    latitude: float | None
    longitude: float | None
    crs: str = "EPSG:4326"
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    method: str = ""
    radius_m: float | None = None
    confidence_level: float | None = None
    calibration_status: str = "uncalibrated"
    sources: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    failure_reason: str | None = None
    algorithm_version: str = ALGORITHM_VERSION
    residuals_m: list[float] = field(default_factory=list)


def estimate_cell_id(observations: list[CellObservation]) -> PositionEstimate:
    """Serving-cell centroid baseline. Never claims exact subscriber location."""
    if not observations:
        return PositionEstimate(
            status="failed",
            latitude=None,
            longitude=None,
            method="cell_id",
            calibration_status="insufficient_data",
            failure_reason="No cell observations provided.",
        )

    serving = next((o for o in observations if o.is_serving), observations[0])
    return PositionEstimate(
        status="completed",
        latitude=serving.tower_lat,
        longitude=serving.tower_lon,
        method="cell_id",
        radius_m=None,
        confidence_level=None,
        calibration_status="uncalibrated",
        sources=[f"cell:{serving.cell_id}"],
        warnings=["Coarse serving-cell centroid; not an exact device coordinate."],
    )


def estimate_weighted_centroid(observations: list[CellObservation]) -> PositionEstimate:
    """Weighted centroid in local UTM metric coordinates using RSRP-derived weights."""
    if not observations:
        return PositionEstimate(
            status="failed",
            latitude=None,
            longitude=None,
            method="weighted_centroid",
            calibration_status="insufficient_data",
            failure_reason="No cell observations provided.",
        )

    projector = LocalUTMProjector(observations[0].tower_lat, observations[0].tower_lon)
    xs, ys, weights = [], [], []
    for obs in observations:
        x, y = projector.to_xy(obs.tower_lat, obs.tower_lon)
        if obs.rsrp_dbm is not None:
            # Convert dBm to linear relative power weight
            w = max(1e-6, 10.0 ** ((obs.rsrp_dbm + 140.0) / 10.0)) * obs.weight
        else:
            w = max(1e-6, obs.weight)
        xs.append(x)
        ys.append(y)
        weights.append(w)

    w_arr = np.asarray(weights, dtype=float)
    w_sum = float(np.sum(w_arr))
    x_est = float(np.sum(np.asarray(xs) * w_arr) / w_sum)
    y_est = float(np.sum(np.asarray(ys) * w_arr) / w_sum)
    lat_est, lon_est = projector.to_lat_lon(x_est, y_est)

    warnings = []
    if len(observations) == 1:
        warnings.append("Only one cell observation available; degraded to serving-cell centroid.")

    return PositionEstimate(
        status="completed",
        latitude=lat_est,
        longitude=lon_est,
        method="weighted_centroid",
        calibration_status="uncalibrated",
        sources=[f"cell:{o.cell_id}" for o in observations],
        warnings=warnings,
    )


def estimate_multilateration_nls(
    observations: list[CellObservation],
    path_loss_params: PathLossParams | None = None,
) -> PositionEstimate:
    """
    Nonlinear least-squares multilateration in local UTM metric coordinates.
    Requires >= 3 non-collinear cells with explicit distances or calibrated RSRP.
    """
    if len(observations) < 3:
        return PositionEstimate(
            status="failed",
            latitude=None,
            longitude=None,
            method="multilateration_nls",
            calibration_status="insufficient_data",
            failure_reason=f"Multilateration requires >= 3 observations, got {len(observations)}.",
        )

    params = path_loss_params or PathLossParams()
    projector = LocalUTMProjector(observations[0].tower_lat, observations[0].tower_lon)

    towers_xy: list[tuple[float, float]] = []
    distances: list[float] = []
    weights: list[float] = []
    warnings: list[str] = []

    for obs in observations:
        xy = projector.to_xy(obs.tower_lat, obs.tower_lon)
        if obs.distance_m is not None and obs.distance_m > 0:
            d = float(obs.distance_m)
        elif obs.rsrp_dbm is not None:
            d = rsrp_to_distance_m(obs.rsrp_dbm, params)
            if path_loss_params is None:
                warnings.append("Using uncalibrated default path-loss parameters for RSRP->distance.")
        else:
            return PositionEstimate(
                status="failed",
                latitude=None,
                longitude=None,
                method="multilateration_nls",
                calibration_status="insufficient_data",
                failure_reason=f"Observation for cell {obs.cell_id} lacks distance_m and rsrp_dbm.",
            )
        towers_xy.append(xy)
        distances.append(d)
        weights.append(max(1e-3, obs.weight))

    pts = np.asarray(towers_xy, dtype=float)
    dists = np.asarray(distances, dtype=float)
    w_sqrt = np.sqrt(np.asarray(weights, dtype=float))

    # Check for degenerate (collinear) tower geometry
    centered = pts - np.mean(pts, axis=0)
    _, singular_values, _ = np.linalg.svd(centered, full_matrices=False)
    if len(singular_values) < 2 or singular_values[1] < 10.0:
        return PositionEstimate(
            status="failed",
            latitude=None,
            longitude=None,
            method="multilateration_nls",
            calibration_status="insufficient_data",
            failure_reason="Degenerate (collinear or co-located) cell-site geometry.",
        )

    x0 = np.mean(pts, axis=0)

    def _residuals(p: np.ndarray) -> np.ndarray:
        predicted_dists = np.linalg.norm(pts - p, axis=1)
        return w_sqrt * (predicted_dists - dists)

    result = least_squares(_residuals, x0, method="trf", loss="soft_l1", f_scale=50.0)
    lat_est, lon_est = projector.to_lat_lon(float(result.x[0]), float(result.x[1]))
    raw_residuals = (np.linalg.norm(pts - result.x, axis=1) - dists).tolist()

    return PositionEstimate(
        status="completed",
        latitude=lat_est,
        longitude=lon_est,
        method="multilateration_nls",
        calibration_status="uncalibrated",
        sources=[f"cell:{o.cell_id}" for o in observations],
        warnings=list(dict.fromkeys(warnings)),
        residuals_m=[float(r) for r in raw_residuals],
    )
