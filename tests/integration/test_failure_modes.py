from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.api.main import app
from backend.core.database import Base, get_db
from backend.core.models import ConsentRecord, Device


def _make_client_and_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), TestingSessionLocal


def test_critical_failure_modes():
    client, SessionLocal = _make_client_and_session()

    client.post(
        "/api/v1/users/register",
        json={"email": "failtest@example.org", "password": "strongpassword1", "role": "researcher"},
    )
    token = client.post(
        "/api/v1/auth/token", data={"username": "failtest@example.org", "password": "strongpassword1"}
    ).json()["access_token"]
    hdr = {"Authorization": f"Bearer {token}"}

    # 1. Non-enrolled device rejected (403)
    r_unauth = client.post(
        "/api/v1/position/estimate",
        json={"device_ref": "dev-unknown", "authorisation_ref": "auth-unknown", "method": "cell_id"},
        headers=hdr,
    )
    assert r_unauth.status_code == 403

    # Enrol device + grant consent
    device_ref = client.post(
        "/api/v1/devices/enroll",
        json={"raw_identifier": "pixel-fail-test", "device_model": "Pixel", "os_version": "15"},
        headers=hdr,
    ).json()["device_ref"]
    auth_ref = client.post(
        "/api/v1/consents",
        json={"device_ref": device_ref, "purpose": "controlled_research", "scope": "cellular_and_gnss"},
        headers=hdr,
    ).json()["authorisation_ref"]

    # 2. No measurements yet -> 404
    r_empty = client.post(
        "/api/v1/position/estimate",
        json={"device_ref": device_ref, "authorisation_ref": auth_ref, "method": "cell_id"},
        headers=hdr,
    )
    assert r_empty.status_code == 404

    # 3. Purpose mismatch -> 403
    r_purpose = client.post(
        "/api/v1/position/estimate",
        json={
            "device_ref": device_ref,
            "authorisation_ref": auth_ref,
            "method": "cell_id",
            "purpose": "commercial_ads",
        },
        headers=hdr,
    )
    assert r_purpose.status_code == 403

    # 4. Stale measurement -> 422
    stale_ts = (datetime.now(UTC) - timedelta(hours=2)).isoformat()
    client.post(
        "/api/v1/cells",
        json={"mcc": 404, "mnc": 10, "cell_id": "C-ONLY-1", "rat": "LTE", "latitude": 17.72, "longitude": 83.30},
        headers=hdr,
    )
    client.post(
        "/api/v1/measurements",
        json={
            "measurement_id": "m-stale-1",
            "source_type": "android_collector",
            "device_ref": device_ref,
            "timestamp": stale_ts,
            "network": {"rat": "LTE", "mcc": 404, "mnc": 10, "cell_id": "C-ONLY-1"},
            "radio": {"rsrp_dbm": -90.0},
            "provenance": {"authorisation_ref": auth_ref},
        },
        headers=hdr,
    )
    r_stale = client.post(
        "/api/v1/position/estimate",
        json={"device_ref": device_ref, "authorisation_ref": auth_ref, "method": "cell_id"},
        headers=hdr,
    )
    assert r_stale.status_code == 422

    # 5. Fresh measurement with only 1 cell -> multilateration returns status="failed" (no fake coords)
    client.post(
        "/api/v1/measurements",
        json={
            "measurement_id": "m-fresh-1",
            "source_type": "android_collector",
            "device_ref": device_ref,
            "timestamp": datetime.now(UTC).isoformat(),
            "network": {"rat": "LTE", "mcc": 404, "mnc": 10, "cell_id": "C-ONLY-1"},
            "radio": {"rsrp_dbm": -90.0},
            "provenance": {"authorisation_ref": auth_ref},
        },
        headers=hdr,
    )
    r_insufficient = client.post(
        "/api/v1/position/estimate",
        json={"device_ref": device_ref, "authorisation_ref": auth_ref, "method": "multilateration_nls"},
        headers=hdr,
    )
    assert r_insufficient.status_code == 200
    assert r_insufficient.json()["status"] == "failed"
    assert r_insufficient.json()["latitude"] is None

    # 6. Expired consent -> 403
    with SessionLocal() as db:
        dev = db.query(Device).filter(Device.pseudonymous_ref == device_ref).first()
        consent = db.query(ConsentRecord).filter(ConsentRecord.device_id == dev.id).first()
        consent.expires_at = datetime.now(UTC) - timedelta(minutes=5)
        db.commit()

    r_expired = client.post(
        "/api/v1/position/estimate",
        json={"device_ref": device_ref, "authorisation_ref": auth_ref, "method": "cell_id"},
        headers=hdr,
    )
    assert r_expired.status_code == 403
