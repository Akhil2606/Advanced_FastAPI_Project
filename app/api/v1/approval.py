from fastapi import APIRouter, Depends

from sqlalchemy.orm import Session

from app.core.audit import create_audit_log

from app.core.dependencies import (
    get_current_company,
    get_current_user,
    get_database
)

from app.models.approval import ApprovalRequest


router = APIRouter()


@router.post("/approvals")
def create_approval_request(
    entity: str,
    entity_id: int,
    required_level: int,
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user),
    company_id: int = Depends(get_current_company)
):
    if required_level < 1:
        return {
            "error": "required_level must be at least 1"
        }

    approval = ApprovalRequest(
        entity=entity,
        entity_id=entity_id,
        company_id=company_id,
        requested_by=current_user["email"],
        required_level=required_level,
        current_level=0,
        status="PENDING"
    )

    db.add(approval)
    db.commit()
    db.refresh(approval)

    create_audit_log(
        db=db,
        user_email=current_user["email"],
        action="CREATE",
        entity="APPROVAL",
        entity_id=str(approval.id),
        company_id=company_id
    )

    return {
        "message": "Approval request created",
        "approval": {
            "id": approval.id,
            "entity": approval.entity,
            "entity_id": approval.entity_id,
            "company_id": approval.company_id,
            "requested_by": approval.requested_by,
            "required_level": approval.required_level,
            "current_level": approval.current_level,
            "status": approval.status
        }
    }


@router.post("/approvals/{approval_id}/approve")
def approve_request(
    approval_id: int,
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user),
    company_id: int = Depends(get_current_company)
):
    approval = (
        db.query(ApprovalRequest)
        .filter(
            ApprovalRequest.id == approval_id,
            ApprovalRequest.company_id == company_id
        )
        .first()
    )

    if not approval:
        return {
            "error": "Approval request not found"
        }

    if approval.status != "PENDING":
        return {
            "error": (
                f"Approval request is already "
                f"{approval.status}"
            )
        }

    approval.current_level += 1

    if approval.current_level >= approval.required_level:
        approval.status = "APPROVED"

    db.commit()
    db.refresh(approval)

    create_audit_log(
        db=db,
        user_email=current_user["email"],
        action="APPROVE",
        entity="APPROVAL",
        entity_id=str(approval.id),
        company_id=company_id
    )

    return {
        "message": "Approval processed",
        "approval": {
            "id": approval.id,
            "entity": approval.entity,
            "entity_id": approval.entity_id,
            "company_id": approval.company_id,
            "required_level": approval.required_level,
            "current_level": approval.current_level,
            "status": approval.status
        }
    }


@router.post("/approvals/{approval_id}/reject")
def reject_request(
    approval_id: int,
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user),
    company_id: int = Depends(get_current_company)
):
    approval = (
        db.query(ApprovalRequest)
        .filter(
            ApprovalRequest.id == approval_id,
            ApprovalRequest.company_id == company_id
        )
        .first()
    )

    if not approval:
        return {
            "error": "Approval request not found"
        }

    if approval.status != "PENDING":
        return {
            "error": (
                f"Approval request is already "
                f"{approval.status}"
            )
        }

    approval.status = "REJECTED"

    db.commit()
    db.refresh(approval)

    create_audit_log(
        db=db,
        user_email=current_user["email"],
        action="REJECT",
        entity="APPROVAL",
        entity_id=str(approval.id),
        company_id=company_id
    )

    return {
        "message": "Approval request rejected",
        "approval": {
            "id": approval.id,
            "entity": approval.entity,
            "entity_id": approval.entity_id,
            "company_id": approval.company_id,
            "required_level": approval.required_level,
            "current_level": approval.current_level,
            "status": approval.status
        }
    }


@router.get("/approvals")
def get_approvals(
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user),
    company_id: int = Depends(get_current_company)
):
    approvals = (
        db.query(ApprovalRequest)
        .filter(
            ApprovalRequest.company_id == company_id
        )
        .order_by(
            ApprovalRequest.created_at.desc()
        )
        .all()
    )

    return {
        "company_id": company_id,
        "count": len(approvals),
        "approvals": [
            {
                "id": approval.id,
                "entity": approval.entity,
                "entity_id": approval.entity_id,
                "requested_by": approval.requested_by,
                "required_level": approval.required_level,
                "current_level": approval.current_level,
                "status": approval.status,
                "created_at": approval.created_at,
                "updated_at": approval.updated_at
            }
            for approval in approvals
        ]
    }