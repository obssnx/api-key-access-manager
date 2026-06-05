from sqlalchemy.orm import Session

from app.models.audit import AuditLog
from app.models.enums import AuditAction


def record_audit(
    db: Session,
    action: AuditAction,
    actor_user_id: str | None = None,
    target_type: str | None = None,
    target_id: str | None = None,
    details: dict | None = None,
    ip_address: str | None = None,
) -> AuditLog:
    audit_log = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        details=details,
        ip_address=ip_address,
    )
    db.add(audit_log)
    db.flush()
    return audit_log

