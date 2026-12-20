from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from backend.core.models import Measurement


@dataclass
class DataQualityReport:
    """Summary of measurement dataset quality, missingness, freshness, and distributions."""

    total_records: int
    missingness_pct: dict[str, float]
    stale_records_count: int
    stale_threshold_seconds: int
    source_distribution: dict[str, int]
    rat_distribution: dict[str, int]
    unique_cells: int
    unique_devices: int
    spatial_bounds: dict[str, float] | None
    temporal_bounds: dict[str, str] | None


def compute_data_quality_report(
    db: Session, *, stale_threshold_seconds: int = 300, now: datetime | None = None
) -> DataQualityReport:
    """Compute data-quality metrics across stored measurements without exposing PII."""
    rows = db.query(Measurement).all()
    total = len(rows)
    if total == 0:
        return DataQualityReport(
            total_records=0,
            missingness_pct={
                "rsrp_dbm": 0.0,
                "rsrq_db": 0.0,
                "rssi_dbm": 0.0,
                "timing_advance": 0.0,
                "reference_position": 0.0,
            },
            stale_records_count=0,
            stale_threshold_seconds=stale_threshold_seconds,
            source_distribution={},
            rat_distribution={},
            unique_cells=0,
            unique_devices=0,
            spatial_bounds=None,
            temporal_bounds=None,
        )

    ref_now = now or datetime.now(UTC)
    missing_counts = Counter[str]()
    source_dist = Counter[str]()
    rat_dist = Counter[str]()
    cells = set[str]()
    devices = set[str]()
    lats: list[float] = []
    lons: list[float] = []
    timestamps: list[datetime] = []
    stale_count = 0

    for r in rows:
        if r.rsrp_dbm is None:
            missing_counts["rsrp_dbm"] += 1
        if r.rsrq_db is None:
            missing_counts["rsrq_db"] += 1
        if r.rssi_dbm is None:
            missing_counts["rssi_dbm"] += 1
        if r.timing_advance is None:
            missing_counts["timing_advance"] += 1
        if r.ref_latitude is None or r.ref_longitude is None:
            missing_counts["reference_position"] += 1
        else:
            lats.append(r.ref_latitude)
            lons.append(r.ref_longitude)

        source_dist[r.source_type] += 1
        rat_dist[r.rat] += 1
        cells.add(f"{r.mcc}-{r.mnc}-{r.cell_id}")
        devices.add(r.device_ref)

        ts = r.measured_at if r.measured_at.tzinfo is not None else r.measured_at.replace(tzinfo=UTC)
        timestamps.append(ts)
        if (ref_now - ts).total_seconds() > stale_threshold_seconds:
            stale_count += 1

    missingness_pct = {
        field: round((missing_counts[field] / total) * 100.0, 2)
        for field in ("rsrp_dbm", "rsrq_db", "rssi_dbm", "timing_advance", "reference_position")
    }
    spatial_bounds = (
        {
            "min_lat": min(lats),
            "max_lat": max(lats),
            "min_lon": min(lons),
            "max_lon": max(lons),
        }
        if lats
        else None
    )
    temporal_bounds = {
        "earliest": min(timestamps).isoformat(),
        "latest": max(timestamps).isoformat(),
    }

    return DataQualityReport(
        total_records=total,
        missingness_pct=missingness_pct,
        stale_records_count=stale_count,
        stale_threshold_seconds=stale_threshold_seconds,
        source_distribution=dict(source_dist),
        rat_distribution=dict(rat_dist),
        unique_cells=len(cells),
        unique_devices=len(devices),
        spatial_bounds=spatial_bounds,
        temporal_bounds=temporal_bounds,
    )
