from dataclasses import dataclass

import numpy as np

from backend.geospatial.coordinates import geodesic_distance_m
from backend.ml.features import LabeledSample


@dataclass(frozen=True)
class ErrorMetrics:
    """Geodesic positioning error distribution in metres."""

    count: int
    mean_m: float
    median_m: float
    p75_m: float
    p90_m: float
    p95_m: float


def compute_geodesic_metrics(
    true_coords: list[tuple[float, float]], pred_coords: list[tuple[float, float]]
) -> ErrorMetrics:
    if len(true_coords) != len(pred_coords) or not true_coords:
        raise ValueError("true_coords and pred_coords must be non-empty and equal length.")

    errors = [
        geodesic_distance_m(t_lat, t_lon, p_lat, p_lon)
        for (t_lat, t_lon), (p_lat, p_lon) in zip(true_coords, pred_coords, strict=True)
    ]
    arr = np.asarray(errors, dtype=float)
    return ErrorMetrics(
        count=len(errors),
        mean_m=round(float(np.mean(arr)), 2),
        median_m=round(float(np.median(arr)), 2),
        p75_m=round(float(np.percentile(arr, 75)), 2),
        p90_m=round(float(np.percentile(arr, 90)), 2),
        p95_m=round(float(np.percentile(arr, 95)), 2),
    )


def temporal_holdout_split(
    samples: list[LabeledSample], *, test_fraction: float = 0.25
) -> tuple[list[LabeledSample], list[LabeledSample]]:
    """Hold out future observations chronologically to prevent temporal leakage."""
    ordered = sorted(samples, key=lambda s: s.timestamp)
    split_idx = max(1, int(len(ordered) * (1.0 - test_fraction)))
    return ordered[:split_idx], ordered[split_idx:]


def spatial_holdout_split(
    samples: list[LabeledSample], *, test_fraction: float = 0.25
) -> tuple[list[LabeledSample], list[LabeledSample]]:
    """Hold out a contiguous geographical region (easternmost quantile) to test spatial generalisation."""
    ordered = sorted(samples, key=lambda s: s.true_lon)
    split_idx = max(1, int(len(ordered) * (1.0 - test_fraction)))
    return ordered[:split_idx], ordered[split_idx:]


def device_holdout_split(
    samples: list[LabeledSample], *, held_out_device_refs: set[str]
) -> tuple[list[LabeledSample], list[LabeledSample]]:
    """Hold out specific test devices to evaluate cross-phone generalisation."""
    train = [s for s in samples if s.device_ref not in held_out_device_refs]
    test = [s for s in samples if s.device_ref in held_out_device_refs]
    return train, test
