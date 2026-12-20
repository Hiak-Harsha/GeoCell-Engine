import random
from datetime import UTC, datetime, timedelta

from backend.evaluation.splits import (
    device_holdout_split,
    spatial_holdout_split,
    temporal_holdout_split,
)
from backend.geospatial.coordinates import geodesic_distance_m
from backend.ml.features import FEATURE_NAMES, LabeledSample
from backend.ml.trainer import run_residual_benchmark
from backend.positioning.engine import CellObservation
from backend.propagation.calibrator import calibrate_path_loss_exponent
from backend.propagation.path_loss import PathLossParams, distance_to_rsrp_dbm


def test_crowd_calibrated_path_loss_recovers_local_exponent():
    tower_lat, tower_lon = 17.7231, 83.3012
    true_params = PathLossParams(reference_distance_m=100.0, reference_rsrp_dbm=-72.0, path_loss_exponent=3.7)
    samples = []
    for idx in range(12):
        lat = tower_lat + 0.0008 * (idx + 1)
        lon = tower_lon + 0.0005 * (idx + 1)
        d = geodesic_distance_m(tower_lat, tower_lon, lat, lon)
        rsrp = distance_to_rsrp_dbm(d, true_params)
        samples.append((lat, lon, rsrp))

    fitted = calibrate_path_loss_exponent(tower_lat, tower_lon, samples)
    assert abs(fitted.path_loss_exponent - 3.7) < 0.05
    assert abs(fitted.reference_rsrp_dbm - (-72.0)) < 0.5


def test_feature_names_never_contain_identifiers():
    for col in FEATURE_NAMES:
        assert "device" not in col
        assert "phone" not in col
        assert "imsi" not in col


def test_holdout_splits_and_residual_ml_benchmark():
    rng = random.Random(42)
    towers = [
        ("C1", 17.7290, 83.2960),
        ("C2", 17.7285, 83.3080),
        ("C3", 17.7175, 83.3065),
        ("C4", 17.7180, 83.2950),
    ]
    params = PathLossParams(reference_distance_m=100.0, reference_rsrp_dbm=-74.0, path_loss_exponent=3.4)
    base_time = datetime(2026, 12, 1, 10, 0, tzinfo=UTC)

    samples: list[LabeledSample] = []
    for i in range(60):
        dev = "dev-phone-a" if i < 45 else "dev-phone-b"
        # Simulate cross-device RSRP offset (+4 dB on phone B)
        device_offset = 0.0 if dev == "dev-phone-a" else 4.0
        true_lat = 17.7195 + 0.00012 * i + rng.uniform(-0.0002, 0.0002)
        true_lon = 83.2975 + 0.00014 * i + rng.uniform(-0.0002, 0.0002)

        obs: list[CellObservation] = []
        for idx, (cid, t_lat, t_lon) in enumerate(towers):
            d = geodesic_distance_m(true_lat, true_lon, t_lat, t_lon)
            rsrp = distance_to_rsrp_dbm(d, params) + device_offset + rng.gauss(0.0, 0.8)
            obs.append(
                CellObservation(
                    cell_id=cid,
                    tower_lat=t_lat,
                    tower_lon=t_lon,
                    rsrp_dbm=rsrp,
                    is_serving=(idx == 0),
                )
            )
        samples.append(
            LabeledSample(
                sample_id=f"s-{i}",
                device_ref=dev,
                timestamp=base_time + timedelta(minutes=i),
                observations=obs,
                rsrq_db=-10.0,
                timing_advance=None,
                true_lat=true_lat,
                true_lon=true_lon,
            )
        )

    t_train, t_test = temporal_holdout_split(samples, test_fraction=0.25)
    assert max(s.timestamp for s in t_train) < min(s.timestamp for s in t_test)

    s_train, s_test = spatial_holdout_split(samples, test_fraction=0.25)
    assert max(s.true_lon for s in s_train) <= min(s.true_lon for s in s_test)

    d_train, d_test = device_holdout_split(samples, held_out_device_refs={"dev-phone-b"})
    assert all(s.device_ref == "dev-phone-a" for s in d_train)
    assert all(s.device_ref == "dev-phone-b" for s in d_test)

    results = run_residual_benchmark(d_train, d_test, random_seed=42)
    by_name = {r.model_name: r for r in results}
    assert by_name["random_forest_residual"].metrics.median_m < by_name["baseline_weighted_centroid"].metrics.median_m
    assert by_name["xgboost_residual"].metrics.median_m < by_name["baseline_weighted_centroid"].metrics.median_m
