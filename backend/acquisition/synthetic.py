import random
from dataclasses import dataclass
from datetime import UTC, datetime

from backend.geospatial.coordinates import geodesic_distance_m
from backend.positioning.engine import CellObservation
from backend.propagation.path_loss import PathLossParams, distance_to_rsrp_dbm


@dataclass(frozen=True)
class SyntheticScenario:
    """Deterministic synthetic scenario for unit & benchmark validation."""

    true_lat: float
    true_lon: float
    observations: list[CellObservation]
    path_loss_params: PathLossParams
    generated_at: datetime


def generate_synthetic_scenario(
    *,
    seed: int = 42,
    center_lat: float = 17.7231,
    center_lon: float = 83.3012,
    noise_db_std: float = 0.0,
) -> SyntheticScenario:
    """
    Generate a deterministic 4-tower LTE scenario around a local coordinate.
    Explicitly labelled for synthetic/simulated testing only.
    """
    rng = random.Random(seed)
    params = PathLossParams(reference_distance_m=100.0, reference_rsrp_dbm=-75.0, path_loss_exponent=3.2)

    # 4 non-collinear cell towers ~600m-900m around center
    towers = [
        ("SIM-CELL-01", center_lat + 0.0055, center_lon - 0.0045, True),
        ("SIM-CELL-02", center_lat + 0.0048, center_lon + 0.0062, False),
        ("SIM-CELL-03", center_lat - 0.0052, center_lon + 0.0041, False),
        ("SIM-CELL-04", center_lat - 0.0044, center_lon - 0.0058, False),
    ]

    true_lat = center_lat + 0.0011
    true_lon = center_lon - 0.0008

    observations: list[CellObservation] = []
    for cid, t_lat, t_lon, is_serving in towers:
        d_true = geodesic_distance_m(true_lat, true_lon, t_lat, t_lon)
        rsrp = distance_to_rsrp_dbm(d_true, params) + (rng.gauss(0.0, noise_db_std) if noise_db_std > 0 else 0.0)
        observations.append(
            CellObservation(
                cell_id=cid,
                tower_lat=t_lat,
                tower_lon=t_lon,
                rsrp_dbm=round(rsrp, 2),
                distance_m=d_true if noise_db_std == 0.0 else None,
                weight=1.0,
                is_serving=is_serving,
            )
        )

    return SyntheticScenario(
        true_lat=true_lat,
        true_lon=true_lon,
        observations=observations,
        path_loss_params=params,
        generated_at=datetime.now(UTC),
    )
