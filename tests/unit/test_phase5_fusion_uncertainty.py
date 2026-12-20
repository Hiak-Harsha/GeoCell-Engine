import random
from datetime import UTC, datetime, timedelta

from backend.fusion.engine import (
    KalmanPositionTracker,
    SourceEstimate,
    fuse_position_estimates,
)
from backend.uncertainty.conformal import ConformalCalibrator


def test_conformal_calibrator_achieves_target_coverage_and_abstains():
    rng = random.Random(123)
    cal_errors = [abs(rng.gauss(0.0, 40.0)) for _ in range(200)]
    test_errors = [abs(rng.gauss(0.0, 40.0)) for _ in range(200)]

    cal = ConformalCalibrator.fit(cal_errors, alpha=0.10)
    coverage = cal.evaluate_coverage(test_errors)
    assert coverage >= 0.84
    assert cal.should_abstain(max_acceptable_radius_m=cal.radius_m - 1.0) is True
    assert cal.should_abstain(max_acceptable_radius_m=cal.radius_m + 10.0) is False


def test_fusion_combines_compatible_sources_and_rejects_stale():
    now = datetime.now(UTC)
    sources = [
        SourceEstimate("gnss", 17.7231, 83.3012, sigma_m=8.0, timestamp=now, is_calibrated=True),
        SourceEstimate("ml_residual", 17.7233, 83.3014, sigma_m=35.0, timestamp=now, is_calibrated=True),
        SourceEstimate(
            "stale_cell",
            17.7500,
            83.3500,
            sigma_m=50.0,
            timestamp=now - timedelta(seconds=900),
            is_calibrated=False,
        ),
    ]
    res = fuse_position_estimates(sources, max_age_seconds=300, now=now)
    assert res.status == "completed"
    assert res.calibration_status == "calibrated"
    assert res.participating_sources == ["gnss", "ml_residual"]
    assert res.rejected_sources == ["stale_cell"]
    assert res.radius_m is not None and res.radius_m < 25.0


def test_fusion_detects_and_reports_conflict():
    now = datetime.now(UTC)
    sources = [
        SourceEstimate("gnss", 17.7231, 83.3012, sigma_m=10.0, timestamp=now, is_calibrated=True),
        SourceEstimate("cellular", 17.7350, 83.3150, sigma_m=50.0, timestamp=now, is_calibrated=True),
    ]
    res = fuse_position_estimates(sources, conflict_threshold_m=500.0, now=now)
    assert res.status == "conflicted"
    assert res.calibration_status == "conflicting_sources"
    assert res.conflict_distance_m is not None and res.conflict_distance_m > 1000.0
    assert any("Conflicting sources" in w for w in res.warnings)


def test_kalman_tracker_smooths_and_rejects_outlier():
    tracker = KalmanPositionTracker(initial_x=0.0, initial_y=0.0, initial_sigma_m=10.0)
    x1, _y1, ok1 = tracker.update(2.0, 1.0, sigma_m=5.0, dt_seconds=1.0)
    assert ok1 is True
    assert 0.0 < x1 < 2.5

    # Inject huge 5000m jump outlier -> should be rejected by Mahalanobis gate
    x2, _y2, ok2 = tracker.update(5000.0, 5000.0, sigma_m=5.0, dt_seconds=1.0)
    assert ok2 is False
    assert abs(x2) < 20.0
