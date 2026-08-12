from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.models.user import User


def create_audit_log(
    db: Session,
    user_email: str,
    action: str,
    entity: str,
    entity_id: str | None = None,
    company_id: int | None = None
):
    if company_id is None:
        user = (
            db.query(User)
            .filter(
                User.email == user_email
            )
            .first()
        )

        if user:
            company_id = user.company_id

    audit_log = AuditLog(
        user_email=user_email,
        company_id=company_id,
        action=action,
        entity=entity,
        entity_id=entity_id
    )

    db.add(audit_log)
    db.commit()

    return audit_log