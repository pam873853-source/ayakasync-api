from sqlalchemy.orm import Session

from backend.models import AdminLog


def log_admin(db: Session, admin_id: int | None, action: str, entity_type: str, entity_id: str | int | None, metadata: dict | None = None, ip_address: str | None = None) -> AdminLog:
    entry = AdminLog(
        admin_user_id=admin_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        admin_metadata=metadata or {},
        ip_address=ip_address,
    )
    db.add(entry)
    return entry
