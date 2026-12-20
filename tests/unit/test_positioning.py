from backend.acquisition.synthetic import generate_synthetic_scenario
from backend.geospatial.coordinates import geodesic_distance_m
from backend.positioning.engine import (
    CellObservation,
    estimate_cell_id,
    estimate_multilateration_nls,
    estimate_weighted_centroid,
)


def test_cell_id_returns_serving_tower():
    scenario = generate_synthetic_scenario(seed=1)
    est = estimate_cell_id(scenario.observations)
    assert est.status == "completed"
    assert est.method == "cell_id"
    assert est.latitude == scenario.observations[0].tower_lat
    assert est.longitude == scenario.observations[0].tower_lon


def test_weighted_centroid_beats_or_matches_bounded_region():
    scenario = generate_synthetic_scenario(seed=7)
    est = estimate_weighted_centroid(scenario.observations)
    assert est.status == "completed"
    assert est.latitude is not None and est.longitude is not None
    err_m = geodesic_distance_m(scenario.true_lat, scenario.true_lon, est.latitude, est.longitude)
    assert err_m < 500.0


def test_multilateration_recovers_exact_synthetic_position():
    scenario = generate_synthetic_scenario(seed=42, noise_db_std=0.0)
    est = estimate_multilateration_nls(scenario.observations, scenario.path_loss_params)
    assert est.status == "completed"
    assert est.latitude is not None and est.longitude is not None
    err_m = geodesic_distance_m(scenario.true_lat, scenario.true_lon, est.latitude, est.longitude)
    assert err_m < 1.0


def test_multilateration_fails_on_collinear_geometry():
    collinear = [
        CellObservation("C1", 17.7000, 83.3000, distance_m=300.0),
        CellObservation("C2", 17.7000, 83.3050, distance_m=300.0),
        CellObservation("C3", 17.7000, 83.3100, distance_m=300.0),
    ]
    est = estimate_multilateration_nls(collinear)
    assert est.status == "failed"
    assert est.latitude is None
    assert "Degenerate" in (est.failure_reason or "")


def test_multilateration_fails_when_fewer_than_three_cells():
    two_cells = [
        CellObservation("C1", 17.7000, 83.3000, distance_m=300.0),
        CellObservation("C2", 17.7050, 83.3050, distance_m=300.0),
    ]
    est = estimate_multilateration_nls(two_cells)
    assert est.status == "failed"
    assert est.calibration_status == "insufficient_data"
