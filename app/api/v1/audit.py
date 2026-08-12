from fastapi import APIRouter, Depends

from sqlalchemy.orm import Session

from app.core.dependencies import (
    get_current_company,
    get_database,
    get_current_user
)

from app.models.audit_log import AuditLog


router = APIRouter()


@router.get("/audit-logs")
def get_audit_logs(
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user),
    company_id: int = Depends(get_current_company)
):
    logs = (
        db.query(AuditLog)
        .filter(
            AuditLog.company_id == company_id
        )
        .order_by(
            AuditLog.created_at.desc()
        )
        .all()
    )

    return {
        "company_id": company_id,
        "count": len(logs),
        "audit_logs": [
            {
                "id": log.id,
                "user_email": log.user_email,
                "company_id": log.company_id,
                "action": log.action,
                "entity": log.entity,
                "entity_id": log.entity_id,
                "created_at": log.created_at
            }
            for log in logs
        ]
    }