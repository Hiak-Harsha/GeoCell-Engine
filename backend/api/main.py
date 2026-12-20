import json
import uuid
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.acquisition.operator import UnavailableOperatorAdapter
from backend.acquisition.public_opencellid import import_opencellid_csv
from backend.acquisition.schemas import MeasurementIn, PositionRequestIn, PositionResponseOut
from backend.audit.service import record_audit_event
from backend.consent.service import validate_active_authorisation
from backend.core.database import Base, engine, get_db
from backend.core.models import (
    AuditLog,
    CellSite,
    ConsentRecord,
    Device,
    Measurement,
    PositionEstimateRecord,
    User,
)
from backend.data_quality.pipeline import compute_data_quality_report
from backend.evaluation.splits import (
    device_holdout_split,
    spatial_holdout_split,
    temporal_holdout_split,
)
from backend.fusion.engine import SourceEstimate, fuse_position_estimates
from backend.identity.security import (
    VALID_ROLES,
    create_access_token,
    get_current_user,
    hash_password,
    pseudonymise_identifier,
    require_roles,
    verify_password,
)
from backend.ml.features import LabeledSample
from backend.ml.trainer import run_residual_benchmark
from backend.positioning.engine import (
    CellObservation,
    estimate_cell_id,
    estimate_multilateration_nls,
    estimate_weighted_centroid,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="MNGRE — Mobile Network Geolocation Research Engine",
    version="0.1.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def add_correlation_id(request: Request, call_next):
    correlation_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.correlation_id = correlation_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = correlation_id
    return response


# --- Auth & Users ---
class UserRegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: str = "researcher"


@app.get("/api/v1/health")
def health_check():
    return {"status": "ok", "service": "mngre-api", "version": "0.1.0"}


@app.get("/api/v1/ready")
def readiness_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ready", "database": "connected"}


@app.post("/api/v1/users/register", status_code=status.HTTP_201_CREATED)
def register_user(payload: UserRegisterIn, request: Request, db: Session = Depends(get_db)):
    if payload.role not in VALID_ROLES:
        raise HTTPException(status_code=400, detail=f"Invalid role. Allowed: {sorted(VALID_ROLES)}")
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered.")
    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    db.flush()
    record_audit_event(
        db,
        actor_id=user.id,
        actor_role=user.role,
        action="user_registered",
        resource_type="user",
        resource_id=str(user.id),
        correlation_id=request.state.correlation_id,
    )
    db.commit()
    return {"id": user.id, "email": user.email, "role": user.role}


@app.post("/api/v1/auth/token")
def login_for_token(
    form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.email == form_data.username, User.is_active.is_(True)).first()
    if user is None or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = create_access_token(user.email, user.role, user.id)
    return {"access_token": token, "token_type": "bearer", "role": user.role}


# --- Devices & Consent ---
class DeviceEnrollIn(BaseModel):
    raw_identifier: str = Field(min_length=4, max_length=128)
    device_model: str = Field(min_length=1, max_length=128)
    os_version: str = Field(min_length=1, max_length=64)


@app.post("/api/v1/devices/enroll", status_code=status.HTTP_201_CREATED)
def enroll_device(
    payload: DeviceEnrollIn,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("administrator", "researcher", "device_owner")),
):
    pseudo_ref = pseudonymise_identifier(payload.raw_identifier)
    existing = db.query(Device).filter(Device.pseudonymous_ref == pseudo_ref).first()
    if existing:
        return {"device_ref": existing.pseudonymous_ref, "status": existing.status}
    device = Device(
        pseudonymous_ref=pseudo_ref,
        device_model=payload.device_model,
        os_version=payload.os_version,
        owner_user_id=current_user.id,
        status="enrolled",
    )
    db.add(device)
    db.flush()
    record_audit_event(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="device_enrolled",
        resource_type="device",
        resource_id=device.pseudonymous_ref,
        correlation_id=request.state.correlation_id,
    )
    db.commit()
    return {"device_ref": device.pseudonymous_ref, "status": device.status}


@app.get("/api/v1/devices")
def list_devices(
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    devices = db.query(Device).all()
    return [
        {
            "device_ref": d.pseudonymous_ref,
            "device_model": d.device_model,
            "os_version": d.os_version,
            "status": d.status,
            "created_at": d.created_at,
        }
        for d in devices
    ]


class ConsentCreateIn(BaseModel):
    device_ref: str
    purpose: str = Field(default="controlled_research", min_length=1, max_length=128)
    scope: str = Field(default="cellular_and_gnss", min_length=1, max_length=128)
    valid_days: int = Field(default=30, ge=1, le=365)


@app.post("/api/v1/consents", status_code=status.HTTP_201_CREATED)
def grant_consent(
    payload: ConsentCreateIn,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("administrator", "researcher", "device_owner")),
):
    device = db.query(Device).filter(Device.pseudonymous_ref == payload.device_ref).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found.")
    auth_ref = f"auth-{uuid.uuid4().hex[:16]}"
    consent = ConsentRecord(
        authorisation_ref=auth_ref,
        device_id=device.id,
        purpose=payload.purpose,
        scope=payload.scope,
        expires_at=datetime.now(UTC) + timedelta(days=payload.valid_days),
        status="active",
    )
    db.add(consent)
    db.flush()
    record_audit_event(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="consent_granted",
        resource_type="consent",
        resource_id=auth_ref,
        purpose=payload.purpose,
        correlation_id=request.state.correlation_id,
    )
    db.commit()
    return {
        "authorisation_ref": consent.authorisation_ref,
        "device_ref": device.pseudonymous_ref,
        "purpose": consent.purpose,
        "status": consent.status,
        "expires_at": consent.expires_at,
    }


@app.post("/api/v1/consents/{authorisation_ref}/revoke")
def revoke_consent(
    authorisation_ref: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("administrator", "researcher", "device_owner")),
):
    consent = (
        db.query(ConsentRecord)
        .filter(ConsentRecord.authorisation_ref == authorisation_ref)
        .first()
    )
    if not consent:
        raise HTTPException(status_code=404, detail="Consent record not found.")
    consent.status = "revoked"
    consent.revoked_at = datetime.now(UTC)
    record_audit_event(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="consent_revoked",
        resource_type="consent",
        resource_id=authorisation_ref,
        correlation_id=request.state.correlation_id,
    )
    db.commit()
    return {"authorisation_ref": authorisation_ref, "status": consent.status}


# --- Cell Sites & Measurements ---
class CellSiteIn(BaseModel):
    mcc: int = Field(ge=100, le=999)
    mnc: int = Field(ge=0, le=999)
    tac: int | None = None
    cell_id: str = Field(min_length=1, max_length=64)
    rat: str = Field(min_length=2, max_length=16)
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    source_type: str = Field(default="public_reference", max_length=32)
    license_ref: str | None = None


@app.post("/api/v1/cells", status_code=status.HTTP_201_CREATED)
def register_cell_site(
    payload: CellSiteIn,
    db: Session = Depends(get_db),
    _current_user: User = Depends(require_roles("administrator", "researcher")),
):
    site = CellSite(**payload.model_dump())
    db.add(site)
    db.commit()
    db.refresh(site)
    return {"id": site.id, "cell_id": site.cell_id}


@app.post("/api/v1/measurements", status_code=status.HTTP_201_CREATED)
def ingest_measurement(
    payload: MeasurementIn,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("administrator", "researcher", "device_owner")),
):
    validate_active_authorisation(
        db,
        device_ref=payload.device_ref,
        authorisation_ref=payload.provenance.authorisation_ref,
    )
    existing = (
        db.query(Measurement)
        .filter(Measurement.measurement_id == payload.measurement_id)
        .first()
    )
    if existing:
        return {"measurement_id": existing.measurement_id, "status": "duplicate_ignored"}

    rec = Measurement(
        measurement_id=payload.measurement_id,
        device_ref=payload.device_ref,
        source_type=payload.source_type,
        rat=payload.network.rat,
        mcc=payload.network.mcc,
        mnc=payload.network.mnc,
        tac=payload.network.tac,
        cell_id=payload.network.cell_id,
        pci=payload.network.pci,
        rsrp_dbm=payload.radio.rsrp_dbm,
        rsrq_db=payload.radio.rsrq_db,
        rssi_dbm=payload.radio.rssi_dbm,
        timing_advance=payload.radio.timing_advance,
        neighbors_json=json.dumps([n.model_dump() for n in payload.neighbors]),
        ref_latitude=payload.reference_position.latitude if payload.reference_position else None,
        ref_longitude=payload.reference_position.longitude if payload.reference_position else None,
        ref_accuracy_m=payload.reference_position.accuracy_m if payload.reference_position else None,
        ref_source=payload.reference_position.source if payload.reference_position else None,
        measured_at=payload.timestamp,
        authorisation_ref=payload.provenance.authorisation_ref,
        schema_version=payload.provenance.schema_version,
    )
    db.add(rec)
    record_audit_event(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="measurement_ingested",
        resource_type="measurement",
        resource_id=payload.measurement_id,
        correlation_id=request.state.correlation_id,
    )
    db.commit()
    return {"measurement_id": rec.measurement_id, "status": "ingested"}


# --- Positioning ---
@app.post("/api/v1/position/estimate", response_model=PositionResponseOut)
def estimate_position(
    payload: PositionRequestIn,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("administrator", "researcher")),
):
    validate_active_authorisation(
        db,
        device_ref=payload.device_ref,
        authorisation_ref=payload.authorisation_ref,
        required_purpose=payload.purpose,
    )

    latest = (
        db.query(Measurement)
        .filter(Measurement.device_ref == payload.device_ref)
        .order_by(Measurement.measured_at.desc())
        .first()
    )
    request_id = f"req-{uuid.uuid4().hex[:16]}"
    if latest is None:
        raise HTTPException(status_code=404, detail="No measurements found for device.")

    measured_at = (
        latest.measured_at
        if latest.measured_at.tzinfo is not None
        else latest.measured_at.replace(tzinfo=UTC)
    )
    age_seconds = (datetime.now(UTC) - measured_at).total_seconds()
    if age_seconds > payload.max_age_seconds:
        raise HTTPException(
            status_code=422,
            detail=f"Latest measurement is stale ({int(age_seconds)}s > {payload.max_age_seconds}s).",
        )

    observations: list[CellObservation] = []
    serving_site = db.query(CellSite).filter(CellSite.cell_id == latest.cell_id).first()
    if serving_site:
        observations.append(
            CellObservation(
                cell_id=latest.cell_id,
                tower_lat=serving_site.latitude,
                tower_lon=serving_site.longitude,
                rsrp_dbm=latest.rsrp_dbm,
                is_serving=True,
            )
        )
    for n in json.loads(latest.neighbors_json):
        site = db.query(CellSite).filter(CellSite.cell_id == n["cell_id"]).first()
        if site:
            observations.append(
                CellObservation(
                    cell_id=n["cell_id"],
                    tower_lat=site.latitude,
                    tower_lon=site.longitude,
                    rsrp_dbm=n.get("rsrp_dbm"),
                    is_serving=False,
                )
            )

    if payload.method == "cell_id":
        est = estimate_cell_id(observations)
    elif payload.method == "weighted_centroid":
        est = estimate_weighted_centroid(observations)
    else:
        est = estimate_multilateration_nls(observations)

    record = PositionEstimateRecord(
        request_id=request_id,
        device_ref=payload.device_ref,
        authorisation_ref=payload.authorisation_ref,
        method=est.method,
        latitude=est.latitude,
        longitude=est.longitude,
        crs=est.crs,
        radius_m=est.radius_m,
        confidence_level=est.confidence_level,
        calibration_status=est.calibration_status,
        sources_json=json.dumps(est.sources),
        warnings_json=json.dumps(est.warnings),
        algorithm_version=est.algorithm_version,
    )
    db.add(record)
    record_audit_event(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="position_estimated",
        resource_type="position_estimate",
        resource_id=request_id,
        purpose=payload.purpose,
        correlation_id=request.state.correlation_id,
        details={"method": est.method, "status": est.status},
    )
    db.commit()

    return PositionResponseOut(
        request_id=request_id,
        status=est.status,
        latitude=est.latitude,
        longitude=est.longitude,
        crs=est.crs,
        method=est.method,
        radius_m=est.radius_m,
        confidence_level=est.confidence_level,
        calibration_status=est.calibration_status,
        sources=est.sources,
        warnings=est.warnings,
        failure_reason=est.failure_reason,
        algorithm_version=est.algorithm_version,
        timestamp=est.timestamp,
    )


@app.get("/api/v1/audit")
def list_audit_logs(
    db: Session = Depends(get_db),
    _current_user: User = Depends(require_roles("administrator", "auditor")),
):
    logs = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(100).all()
    return [
        {
            "id": log.id,
            "actor_id": log.actor_id,
            "actor_role": log.actor_role,
            "action": log.action,
            "resource_type": log.resource_type,
            "resource_id": log.resource_id,
            "purpose": log.purpose,
            "correlation_id": log.correlation_id,
            "created_at": log.created_at,
        }
        for log in logs
    ]


class OpenCelliDCsvIn(BaseModel):
    csv_text: str = Field(min_length=10)


@app.post("/api/v1/cells/import-opencellid", status_code=status.HTTP_201_CREATED)
def import_opencellid_cells(
    payload: OpenCelliDCsvIn,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("administrator", "researcher")),
):
    summary = import_opencellid_csv(db, payload.csv_text)
    record_audit_event(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="opencellid_imported",
        resource_type="cell_sites",
        resource_id=f"rows:{summary.imported_rows}",
        correlation_id=request.state.correlation_id,
    )
    db.commit()
    return {
        "total_rows": summary.total_rows,
        "imported_rows": summary.imported_rows,
        "skipped_rows": summary.skipped_rows,
        "warning": summary.warning,
    }


@app.get("/api/v1/data-quality")
def get_data_quality_report(
    stale_threshold_seconds: int = 300,
    db: Session = Depends(get_db),
    _current_user: User = Depends(require_roles("administrator", "researcher", "auditor")),
):
    report = compute_data_quality_report(db, stale_threshold_seconds=stale_threshold_seconds)
    return {
        "total_records": report.total_records,
        "missingness_pct": report.missingness_pct,
        "stale_records_count": report.stale_records_count,
        "stale_threshold_seconds": report.stale_threshold_seconds,
        "source_distribution": report.source_distribution,
        "rat_distribution": report.rat_distribution,
        "unique_cells": report.unique_cells,
        "unique_devices": report.unique_devices,
        "spatial_bounds": report.spatial_bounds,
        "temporal_bounds": report.temporal_bounds,
    }


@app.get("/api/v1/integrations/operator")
def get_operator_integration_status(
    _current_user: User = Depends(get_current_user),
):
    report = UnavailableOperatorAdapter().integration_report()
    return {
        "provider_name": report.provider_name,
        "status": report.status,
        "supported_interfaces": list(report.supported_interfaces),
        "missing_capabilities": list(report.missing_capabilities),
        "notes": report.notes,
    }


class MlBenchmarkRequestIn(BaseModel):
    split_strategy: str = Field(default="temporal", pattern="^(temporal|spatial|device)$")
    test_fraction: float = Field(default=0.25, gt=0.05, lt=0.8)
    held_out_device_ref: str | None = None
    random_seed: int = 42


@app.post("/api/v1/experiments/ml-benchmark")
def run_ml_benchmark_endpoint(
    payload: MlBenchmarkRequestIn,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("administrator", "researcher")),
):
    rows = (
        db.query(Measurement)
        .filter(Measurement.ref_latitude.is_not(None), Measurement.ref_longitude.is_not(None))
        .all()
    )
    sites = {s.cell_id: s for s in db.query(CellSite).all()}
    samples: list[LabeledSample] = []
    for r in rows:
        obs: list[CellObservation] = []
        if r.cell_id in sites:
            s = sites[r.cell_id]
            obs.append(
                CellObservation(
                    cell_id=r.cell_id,
                    tower_lat=s.latitude,
                    tower_lon=s.longitude,
                    rsrp_dbm=r.rsrp_dbm,
                    is_serving=True,
                )
            )
        for n in json.loads(r.neighbors_json):
            if n["cell_id"] in sites:
                ns = sites[n["cell_id"]]
                obs.append(
                    CellObservation(
                        cell_id=n["cell_id"],
                        tower_lat=ns.latitude,
                        tower_lon=ns.longitude,
                        rsrp_dbm=n.get("rsrp_dbm"),
                        is_serving=False,
                    )
                )
        if obs and r.ref_latitude is not None and r.ref_longitude is not None:
            samples.append(
                LabeledSample(
                    sample_id=r.measurement_id,
                    device_ref=r.device_ref,
                    timestamp=r.measured_at,
                    observations=obs,
                    rsrq_db=r.rsrq_db,
                    timing_advance=r.timing_advance,
                    true_lat=r.ref_latitude,
                    true_lon=r.ref_longitude,
                )
            )

    if len(samples) < 10:
        raise HTTPException(
            status_code=422,
            detail=f"At least 10 GNSS-labeled measurements with known cell sites are required (found {len(samples)}).",
        )

    if payload.split_strategy == "spatial":
        train_s, test_s = spatial_holdout_split(samples, test_fraction=payload.test_fraction)
    elif payload.split_strategy == "device":
        if not payload.held_out_device_ref:
            raise HTTPException(status_code=400, detail="held_out_device_ref required for device split.")
        train_s, test_s = device_holdout_split(
            samples, held_out_device_refs={payload.held_out_device_ref}
        )
    else:
        train_s, test_s = temporal_holdout_split(samples, test_fraction=payload.test_fraction)

    if not train_s or not test_s:
        raise HTTPException(status_code=422, detail="Split produced empty train or test partition.")

    results = run_residual_benchmark(train_s, test_s, random_seed=payload.random_seed)
    record_audit_event(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="ml_benchmark_executed",
        resource_type="experiment",
        resource_id=payload.split_strategy,
        correlation_id=request.state.correlation_id,
        details={"train_count": len(train_s), "test_count": len(test_s)},
    )
    db.commit()

    return {
        "split_strategy": payload.split_strategy,
        "train_count": len(train_s),
        "test_count": len(test_s),
        "results": [
            {
                "model_name": r.model_name,
                "metrics": {
                    "count": r.metrics.count,
                    "mean_m": r.metrics.mean_m,
                    "median_m": r.metrics.median_m,
                    "p75_m": r.metrics.p75_m,
                    "p90_m": r.metrics.p90_m,
                    "p95_m": r.metrics.p95_m,
                },
                "feature_importances": r.feature_importances,
            }
            for r in results
        ],
    }


class FusionSourceIn(BaseModel):
    source_name: str
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    sigma_m: float = Field(gt=0.0, le=50000.0)
    timestamp: datetime
    is_calibrated: bool = False


class PositionFuseRequestIn(BaseModel):
    device_ref: str
    authorisation_ref: str
    purpose: str = "controlled_research"
    conflict_threshold_m: float = Field(default=500.0, gt=0.0)
    sources: list[FusionSourceIn]


@app.post("/api/v1/position/fuse")
def fuse_positions_endpoint(
    payload: PositionFuseRequestIn,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("administrator", "researcher")),
):
    validate_active_authorisation(
        db,
        device_ref=payload.device_ref,
        authorisation_ref=payload.authorisation_ref,
        required_purpose=payload.purpose,
    )
    res = fuse_position_estimates(
        [
            SourceEstimate(
                source_name=s.source_name,
                latitude=s.latitude,
                longitude=s.longitude,
                sigma_m=s.sigma_m,
                timestamp=s.timestamp,
                is_calibrated=s.is_calibrated,
            )
            for s in payload.sources
        ],
        conflict_threshold_m=payload.conflict_threshold_m,
    )
    req_id = f"fuse-{uuid.uuid4().hex[:16]}"
    record_audit_event(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="position_fused",
        resource_type="position_estimate",
        resource_id=req_id,
        purpose=payload.purpose,
        correlation_id=request.state.correlation_id,
        details={"status": res.status, "sources": res.participating_sources},
    )
    db.commit()
    return {
        "request_id": req_id,
        "status": res.status,
        "latitude": res.latitude,
        "longitude": res.longitude,
        "radius_m": res.radius_m,
        "confidence_level": res.confidence_level,
        "calibration_status": res.calibration_status,
        "participating_sources": res.participating_sources,
        "rejected_sources": res.rejected_sources,
        "fusion_algorithm": res.fusion_algorithm,
        "warnings": res.warnings,
        "conflict_distance_m": res.conflict_distance_m,
    }
