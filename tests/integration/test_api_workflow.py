from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.api.main import app
from backend.core.database import Base, get_db


def _make_test_client():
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
    return TestClient(app)


def test_full_consent_positioning_and_revocation_workflow():
    client = _make_test_client()

    # 1. Health & readiness
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/ready").status_code == 200

    # 2. Register researcher & auditor
    assert (
        client.post(
            "/api/v1/users/register",
            json={"email": "res@example.org", "password": "strongpassword1", "role": "researcher"},
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/users/register",
            json={"email": "aud@example.org", "password": "strongpassword2", "role": "auditor"},
        ).status_code
        == 201
    )

    res_token = client.post(
        "/api/v1/auth/token", data={"username": "res@example.org", "password": "strongpassword1"}
    ).json()["access_token"]
    aud_token = client.post(
        "/api/v1/auth/token", data={"username": "aud@example.org", "password": "strongpassword2"}
    ).json()["access_token"]
    res_hdr = {"Authorization": f"Bearer {res_token}"}
    aud_hdr = {"Authorization": f"Bearer {aud_token}"}

    # 3. Enroll device (raw identifier pseudonymised)
    enroll_resp = client.post(
        "/api/v1/devices/enroll",
        json={"raw_identifier": "+919876543210", "device_model": "Pixel 8", "os_version": "Android 15"},
        headers=res_hdr,
    )
    assert enroll_resp.status_code == 201
    device_ref = enroll_resp.json()["device_ref"]
    assert device_ref.startswith("dev-")
    assert "9876543210" not in device_ref

    # 4. Grant consent
    consent_resp = client.post(
        "/api/v1/consents",
        json={"device_ref": device_ref, "purpose": "controlled_research", "scope": "cellular_and_gnss"},
        headers=res_hdr,
    )
    assert consent_resp.status_code == 201
    auth_ref = consent_resp.json()["authorisation_ref"]

    # 5. Register 4 non-collinear cell sites
    cells = [
        ("C1", 17.7286, 83.2967),
        ("C2", 17.7279, 83.3074),
        ("C3", 17.7179, 83.3053),
        ("C4", 17.7187, 83.2954),
    ]
    for cid, lat, lon in cells:
        r = client.post(
            "/api/v1/cells",
            json={"mcc": 404, "mnc": 10, "cell_id": cid, "rat": "LTE", "latitude": lat, "longitude": lon},
            headers=res_hdr,
        )
        assert r.status_code == 201

    # 6. Ingest measurement (idempotent)
    meas_payload = {
        "measurement_id": "meas-e2e-001",
        "source_type": "android_collector",
        "device_ref": device_ref,
        "timestamp": datetime.now(UTC).isoformat(),
        "network": {"rat": "LTE", "mcc": 404, "mnc": 10, "tac": 101, "cell_id": "C1", "pci": 12},
        "radio": {"rsrp_dbm": -88.0, "rsrq_db": -10.0},
        "neighbors": [
            {"cell_id": "C2", "rsrp_dbm": -92.0},
            {"cell_id": "C3", "rsrp_dbm": -95.0},
            {"cell_id": "C4", "rsrp_dbm": -91.0},
        ],
        "provenance": {"authorisation_ref": auth_ref},
    }
    assert client.post("/api/v1/measurements", json=meas_payload, headers=res_hdr).json()["status"] == "ingested"
    assert (
        client.post("/api/v1/measurements", json=meas_payload, headers=res_hdr).json()["status"]
        == "duplicate_ignored"
    )

    # 7. Estimate position
    pos_resp = client.post(
        "/api/v1/position/estimate",
        json={
            "device_ref": device_ref,
            "authorisation_ref": auth_ref,
            "method": "multilateration_nls",
            "purpose": "controlled_research",
        },
        headers=res_hdr,
    )
    assert pos_resp.status_code == 200
    body = pos_resp.json()
    assert body["status"] == "completed"
    assert 17.70 < body["latitude"] < 17.75
    assert 83.28 < body["longitude"] < 83.32

    # 8. Audit check (auditor allowed, researcher forbidden)
    assert client.get("/api/v1/audit", headers=res_hdr).status_code == 403
    audit_resp = client.get("/api/v1/audit", headers=aud_hdr)
    assert audit_resp.status_code == 200
    assert len(audit_resp.json()) >= 4

    # 9. Revoke consent & verify positioning is immediately blocked
    assert client.post(f"/api/v1/consents/{auth_ref}/revoke", headers=res_hdr).status_code == 200
    blocked_resp = client.post(
        "/api/v1/position/estimate",
        json={
            "device_ref": device_ref,
            "authorisation_ref": auth_ref,
            "method": "cell_id",
            "purpose": "controlled_research",
        },
        headers=res_hdr,
    )
    assert blocked_resp.status_code == 403
