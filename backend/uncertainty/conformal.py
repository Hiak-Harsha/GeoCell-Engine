from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class ConformalCalibrator:
    """Split Conformal Prediction calibrator for 2D geodesic positioning error radii."""

    alpha: float
    radius_m: float
    calibration_count: int

    @classmethod
    def fit(cls, calibration_errors_m: list[float], *, alpha: float = 0.10) -> "ConformalCalibrator":
        """Fit finite-sample split conformal quantile q_{1-alpha} on held-out geodesic errors."""
        if not (0.0 < alpha < 1.0):
            raise ValueError("alpha must be in (0, 1).")
        n = len(calibration_errors_m)
        if n < 5:
            raise ValueError("At least 5 held-out calibration errors are required.")
        arr = np.sort(np.asarray(calibration_errors_m, dtype=float))
        # Finite-sample conformal quantile: ceil((n + 1) * (1 - alpha)) / n
        q_level = min(1.0, float(np.ceil((n + 1) * (1.0 - alpha)) / n))
        radius = float(np.quantile(arr, q_level, method="higher"))
        return cls(alpha=alpha, radius_m=round(radius, 2), calibration_count=n)

    def evaluate_coverage(self, test_errors_m: list[float]) -> float:
        """Return empirical fraction of test points falling inside the calibrated radius."""
        if not test_errors_m:
            return 0.0
        covered = sum(1 for e in test_errors_m if e <= self.radius_m)
        return round(covered / len(test_errors_m), 4)

    def should_abstain(self, *, max_acceptable_radius_m: float) -> bool:
        """Abstain when calibrated uncertainty exceeds operational tolerance."""
        return self.radius_m > max_acceptable_radius_m
