from datetime import UTC, datetime, timedelta

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.acquisition.operator import UnavailableOperatorAdapter
from backend.acquisition.public_opencellid import import_opencellid_csv
from backend.core.database import Base
from backend.core.models import Measurement
from backend.data_quality.pipeline import compute_data_quality_report


def _make_session():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool, future=True
    )
    Base.metadata.create_all(bind=engine)
    return sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)()


def test_opencellid_import_preserves_provenance_and_skips_bad_rows():
    db = _make_session()
    csv_data = (
        "radio,mcc,net,area,cell,unit,lon,lat,range,samples,changeable,created,updated,averageSignal\n"
        "LTE,404,10,123,1001,12,83.3012,17.7231,1000,15,1,1700000000,1700000100,-85\n"
        "LTE,404,10,123,BAD_LAT,12,83.3012,99.0,1000,15,1,1700000000,1700000100,-85\n"
    )
    summary = import_opencellid_csv(db, csv_data)
    assert summary.total_rows == 2
    assert summary.imported_rows == 1
    assert summary.skipped_rows == 1
    assert "centroids" in summary.warning


def test_data_quality_pipeline_reports_missingness_and_staleness():
    db = _make_session()
    now = datetime.now(UTC)
    db.add(
        Measurement(
            measurement_id="m1",
            device_ref="dev-1",
            source_type="android_collector",
            rat="LTE",
            mcc=404,
            mnc=10,
            cell_id="C1",
            rsrp_dbm=-90.0,
            timing_advance=None,
            measured_at=now - timedelta(seconds=60),
            authorisation_ref="auth-1",
        )
    )
    db.add(
        Measurement(
            measurement_id="m2",
            device_ref="dev-1",
            source_type="android_collector",
            rat="LTE",
            mcc=404,
            mnc=10,
            cell_id="C2",
            rsrp_dbm=None,
            timing_advance=None,
            measured_at=now - timedelta(seconds=600),
            authorisation_ref="auth-1",
        )
    )
    db.commit()

    report = compute_data_quality_report(db, stale_threshold_seconds=300, now=now)
    assert report.total_records == 2
    assert report.missingness_pct["rsrp_dbm"] == 50.0
    assert report.missingness_pct["timing_advance"] == 100.0
    assert report.stale_records_count == 1
    assert report.unique_cells == 2


def test_operator_adapter_explicitly_reports_blocked_status():
    adapter = UnavailableOperatorAdapter()
    report = adapter.integration_report()
    assert report.status == "BLOCKED_BY_EXTERNAL_DEPENDENCY"
    est = adapter.request_network_position(
        device_ref="dev-1", authorisation_ref="auth-1", purpose="research"
    )
    assert est.status == "failed"
    assert "BLOCKED_BY_EXTERNAL_DEPENDENCY" in (est.failure_reason or "")
