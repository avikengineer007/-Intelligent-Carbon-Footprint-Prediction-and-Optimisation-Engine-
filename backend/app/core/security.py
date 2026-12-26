"""Role-Based Access Control (RBAC) and Audit Logging."""

from fastapi import Header, HTTPException, status
from sqlalchemy.orm import Session
from app.db.models import AuditLog

VALID_ROLES = {"admin", "analyst", "viewer"}


def get_current_actor(
    x_actor: str = Header(default="demo-user"),
    x_role: str = Header(default="admin"),
) -> dict[str, str]:
    role = x_role.lower().strip()
    if role not in VALID_ROLES:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Invalid role: {role}")
    return {"actor": x_actor.strip() or "anonymous", "role": role}


def require_role(*allowed_roles: str):
    def _checker(
        x_actor: str = Header(default="demo-user"),
        x_role: str = Header(default="admin"),
    ) -> dict[str, str]:
        user = get_current_actor(x_actor=x_actor, x_role=x_role)
        if user["role"] not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user['role']}' lacks permission. Required: {allowed_roles}",
            )
        return user

    return _checker


def record_audit(
    db: Session,
    actor: str,
    role: str,
    action: str,
    entity_type: str,
    entity_id: str,
    details: str,
) -> None:
    db.add(
        AuditLog(
            actor=actor,
            role=role,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details,
        )
    )
    db.commit()
