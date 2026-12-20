import json
import uuid

from sqlalchemy.orm import Session

from backend.core.models import AuditLog


def record_audit_event(
    db: Session,
    *,
    actor_id: int | None,
    actor_role: str,
    action: str,
    resource_type: str,
    resource_id: str,
    purpose: str | None = None,
    correlation_id: str | None = None,
    details: dict | None = None,
) -> AuditLog:
    """Append an immutable audit log entry for security and governance traceability."""
    entry = AuditLog(
        actor_id=actor_id,
        actor_role=actor_role,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        purpose=purpose,
        correlation_id=correlation_id or str(uuid.uuid4()),
        details_json=json.dumps(details or {}, default=str),
    )
    db.add(entry)
    db.flush()
    return entry
