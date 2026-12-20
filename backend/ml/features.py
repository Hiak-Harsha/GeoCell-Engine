from dataclasses import dataclass
from datetime import datetime

import numpy as np

from backend.geospatial.coordinates import LocalUTMProjector
from backend.positioning.engine import CellObservation, estimate_weighted_centroid

FEATURE_NAMES = [
    "serving_rsrp",
    "serving_rsrp_missing",
    "serving_rsrq",
    "serving_rsrq_missing",
    "timing_advance",
    "timing_advance_missing",
    "neighbor_count",
    "neighbor_rsrp_mean",
    "neighbor_rsrp_std",
    "neighbor_rsrp_max",
    "diff_rsrp_max_vs_serving",
    "diff_rsrp_mean_vs_serving",
    "baseline_easting_rel",
    "baseline_northing_rel",
]


@dataclass(frozen=True)
class LabeledSample:
    """Leak-free ML sample (device_ref used ONLY for device-holdout splitting, never as a feature)."""

    sample_id: str
    device_ref: str
    timestamp: datetime
    observations: list[CellObservation]
    rsrq_db: float | None
    timing_advance: int | None
    true_lat: float
    true_lon: float


def build_feature_matrix(
    samples: list[LabeledSample], projector: LocalUTMProjector
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Build (X, y_residual_xy, baseline_xy) in local UTM metres.
    y_residual_xy = true_xy - baseline_xy for physics-informed residual correction.
    """
    if not samples:
        return np.empty((0, len(FEATURE_NAMES))), np.empty((0, 2)), np.empty((0, 2))

    origin_x, origin_y = projector.to_xy(samples[0].observations[0].tower_lat, samples[0].observations[0].tower_lon)

    rows: list[list[float]] = []
    targets: list[list[float]] = []
    baselines: list[list[float]] = []

    for s in samples:
        base_est = estimate_weighted_centroid(s.observations)
        if base_est.latitude is None or base_est.longitude is None:
            continue
        bx, by = projector.to_xy(base_est.latitude, base_est.longitude)
        tx, ty = projector.to_xy(s.true_lat, s.true_lon)

        serving = next((o for o in s.observations if o.is_serving), s.observations[0])
        s_rsrp = serving.rsrp_dbm if serving.rsrp_dbm is not None else -110.0
        s_rsrp_missing = 0.0 if serving.rsrp_dbm is not None else 1.0

        s_rsrq = s.rsrq_db if s.rsrq_db is not None else -15.0
        s_rsrq_missing = 0.0 if s.rsrq_db is not None else 1.0

        ta = float(s.timing_advance) if s.timing_advance is not None else 0.0
        ta_missing = 0.0 if s.timing_advance is not None else 1.0

        neighbor_rsrps = [
            o.rsrp_dbm for o in s.observations if not o.is_serving and o.rsrp_dbm is not None
        ]
        n_count = float(len(neighbor_rsrps))
        n_mean = float(np.mean(neighbor_rsrps)) if neighbor_rsrps else s_rsrp
        n_std = float(np.std(neighbor_rsrps)) if len(neighbor_rsrps) > 1 else 0.0
        n_max = float(np.max(neighbor_rsrps)) if neighbor_rsrps else s_rsrp

        # Differential RSRP features reduce cross-device modem RSRP bias
        diff_max = n_max - s_rsrp
        diff_mean = n_mean - s_rsrp

        rows.append(
            [
                s_rsrp,
                s_rsrp_missing,
                s_rsrq,
                s_rsrq_missing,
                ta,
                ta_missing,
                n_count,
                n_mean,
                n_std,
                n_max,
                diff_max,
                diff_mean,
                bx - origin_x,
                by - origin_y,
            ]
        )
        baselines.append([bx, by])
        targets.append([tx - bx, ty - by])

    return (
        np.asarray(rows, dtype=float),
        np.asarray(targets, dtype=float),
        np.asarray(baselines, dtype=float),
    )
