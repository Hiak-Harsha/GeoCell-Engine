from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.core.models import ConsentRecord, Device


def _ensure_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def validate_active_authorisation(
    db: Session, *, device_ref: str, authorisation_ref: str, required_purpose: str | None = None
) -> tuple[Device, ConsentRecord]:
    """Verify device enrollment and active, non-expired, non-revoked consent."""
    device = db.query(Device).filter(Device.pseudonymous_ref == device_ref).first()
    if device is None or device.status != "enrolled":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Device is not enrolled or is inactive.",
        )

    consent = (
        db.query(ConsentRecord)
        .filter(
            ConsentRecord.authorisation_ref == authorisation_ref,
            ConsentRecord.device_id == device.id,
        )
        .first()
    )
    if consent is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Authorisation scope not found for device.",
        )
    if consent.status != "active" or consent.revoked_at is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Authorisation has been revoked or is inactive.",
        )
    if _ensure_utc(consent.expires_at) <= datetime.now(UTC):
        consent.status = "expired"
        db.flush()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Authorisation has expired.",
        )
    if required_purpose and consent.purpose != required_purpose:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Consent purpose '{consent.purpose}' does not authorise '{required_purpose}'.",
        )
    return device, consent
