from dataclasses import dataclass, field
from datetime import UTC, datetime

import numpy as np

from backend.geospatial.coordinates import LocalUTMProjector, geodesic_distance_m


@dataclass(frozen=True)
class SourceEstimate:
    """Independent positioning source input for sensor fusion."""

    source_name: str
    latitude: float
    longitude: float
    sigma_m: float
    timestamp: datetime
    is_calibrated: bool = False


@dataclass
class FusedPositionResult:
    status: str  # completed | conflicted | failed
    latitude: float | None
    longitude: float | None
    radius_m: float | None
    confidence_level: float | None
    calibration_status: str
    participating_sources: list[str] = field(default_factory=list)
    rejected_sources: list[str] = field(default_factory=list)
    fusion_algorithm: str = "inverse_variance_utm"
    warnings: list[str] = field(default_factory=list)
    conflict_distance_m: float | None = None


def _ensure_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def fuse_position_estimates(
    sources: list[SourceEstimate],
    *,
    max_age_seconds: int = 300,
    conflict_threshold_m: float = 500.0,
    now: datetime | None = None,
) -> FusedPositionResult:
    """
    Fuse independent positioning estimates in local UTM coordinates using
    inverse-variance weighting, freshness filtering, and conflict detection.
    """
    if not sources:
        return FusedPositionResult(
            status="failed",
            latitude=None,
            longitude=None,
            radius_m=None,
            confidence_level=None,
            calibration_status="insufficient_data",
            warnings=["No positioning sources provided."],
        )

    ref_now = now or datetime.now(UTC)
    fresh: list[SourceEstimate] = []
    rejected: list[str] = []
    warnings: list[str] = []

    for s in sources:
        age = (ref_now - _ensure_utc(s.timestamp)).total_seconds()
        if age > max_age_seconds or s.sigma_m <= 0:
            rejected.append(s.source_name)
            warnings.append(f"Rejected {s.source_name}: stale ({int(age)}s) or invalid sigma.")
        else:
            fresh.append(s)

    if not fresh:
        return FusedPositionResult(
            status="failed",
            latitude=None,
            longitude=None,
            radius_m=None,
            confidence_level=None,
            calibration_status="stale_measurements",
            rejected_sources=rejected,
            warnings=warnings,
        )

    # Pairwise conflict check across independent sources
    max_sep = 0.0
    for i in range(len(fresh)):
        for j in range(i + 1, len(fresh)):
            sep = geodesic_distance_m(
                fresh[i].latitude, fresh[i].longitude, fresh[j].latitude, fresh[j].longitude
            )
            max_sep = max(max_sep, sep)

    if len(fresh) >= 2 and max_sep > conflict_threshold_m:
        warnings.append(
            f"Conflicting sources detected: max separation {round(max_sep, 1)}m > {conflict_threshold_m}m."
        )

    projector = LocalUTMProjector(fresh[0].latitude, fresh[0].longitude)
    xs, ys, weights = [], [], []
    for s in fresh:
        x, y = projector.to_xy(s.latitude, s.longitude)
        xs.append(x)
        ys.append(y)
        weights.append(1.0 / (s.sigma_m**2))

    w_arr = np.asarray(weights, dtype=float)
    w_sum = float(np.sum(w_arr))
    x_fused = float(np.sum(np.asarray(xs) * w_arr) / w_sum)
    y_fused = float(np.sum(np.asarray(ys) * w_arr) / w_sum)
    fused_sigma = float(np.sqrt(1.0 / w_sum))
    lat_fused, lon_fused = projector.to_lat_lon(x_fused, y_fused)

    all_calibrated = all(s.is_calibrated for s in fresh)
    has_conflict = len(fresh) >= 2 and max_sep > conflict_threshold_m

    return FusedPositionResult(
        status="conflicted" if has_conflict else "completed",
        latitude=lat_fused,
        longitude=lon_fused,
        radius_m=round(fused_sigma * 2.4477, 2),  # 95% 2D chi-square Rayleigh factor
        confidence_level=0.95 if all_calibrated else None,
        calibration_status="conflicting_sources"
        if has_conflict
        else ("calibrated" if all_calibrated else "uncalibrated"),
        participating_sources=[s.source_name for s in fresh],
        rejected_sources=rejected,
        warnings=warnings,
        conflict_distance_m=round(max_sep, 2) if len(fresh) >= 2 else None,
    )


class KalmanPositionTracker:
    """2D constant-velocity Kalman filter in local UTM metres with Mahalanobis outlier gating."""

    def __init__(self, initial_x: float, initial_y: float, initial_sigma_m: float = 50.0) -> None:
        self.state = np.array([initial_x, initial_y, 0.0, 0.0], dtype=float)
        self.P = np.diag([initial_sigma_m**2, initial_sigma_m**2, 10.0, 10.0])
        self.H = np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]])

    def update(
        self,
        meas_x: float,
        meas_y: float,
        sigma_m: float,
        *,
        dt_seconds: float = 1.0,
        process_noise: float = 1.5,
        mahalanobis_gate: float = 9.21,  # 99% chi2(2)
    ) -> tuple[float, float, bool]:
        """Predict and update state; returns (x, y, accepted)."""
        F = np.array(
            [
                [1.0, 0.0, dt_seconds, 0.0],
                [0.0, 1.0, 0.0, dt_seconds],
                [0.0, 0.0, 1.0, 0.0],
                [0.0, 0.0, 0.0, 1.0],
            ]
        )
        Q = np.eye(4) * (process_noise * max(0.1, dt_seconds))
        x_pred = F @ self.state
        P_pred = F @ self.P @ F.T + Q

        z = np.array([meas_x, meas_y], dtype=float)
        R = np.eye(2) * (sigma_m**2)
        y_innov = z - (self.H @ x_pred)
        S = self.H @ P_pred @ self.H.T + R
        mahalanobis_sq = float(y_innov.T @ np.linalg.inv(S) @ y_innov)

        if mahalanobis_sq > mahalanobis_gate:
            self.state = x_pred
            self.P = P_pred
            return float(self.state[0]), float(self.state[1]), False

        K = P_pred @ self.H.T @ np.linalg.inv(S)
        self.state = x_pred + K @ y_innov
        self.P = (np.eye(4) - K @ self.H) @ P_pred
        return float(self.state[0]), float(self.state[1]), True
