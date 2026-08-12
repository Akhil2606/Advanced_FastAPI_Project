import json
import uuid

from fastapi import APIRouter, Depends, Header

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import create_audit_log

from app.core.dependencies import (
    get_current_company,
    get_current_user,
    get_database
)

from app.models.idempotency import IdempotencyRecord


router = APIRouter()


@router.post("/payments")
def create_payment(
    amount: float,
    idempotency_key: str = Header(
        ...,
        alias="Idempotency-Key"
    ),
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user),
    company_id: int = Depends(get_current_company)
):
    if amount <= 0:
        return {
            "error": "Amount must be greater than 0"
        }

    existing_record = (
        db.query(IdempotencyRecord)
        .filter(
            IdempotencyRecord.idempotency_key
            == idempotency_key,
            IdempotencyRecord.company_id
            == company_id
        )
        .first()
    )

    if existing_record:
        return json.loads(
            existing_record.response
        )

    payment_id = str(uuid.uuid4())

    response = {
        "message": "Payment created successfully",
        "payment": {
            "payment_id": payment_id,
            "amount": amount,
            "status": "SUCCESS",
            "user_email": current_user["email"],
            "company_id": company_id
        }
    }

    idempotency_record = IdempotencyRecord(
        idempotency_key=idempotency_key,
        user_email=current_user["email"],
        company_id=company_id,
        response=json.dumps(response)
    )

    try:
        db.add(idempotency_record)
        db.commit()

    except IntegrityError:
        db.rollback()

        existing_record = (
            db.query(IdempotencyRecord)
            .filter(
                IdempotencyRecord.idempotency_key
                == idempotency_key,
                IdempotencyRecord.company_id
                == company_id
            )
            .first()
        )

        if existing_record:
            return json.loads(
                existing_record.response
            )

        raise

    create_audit_log(
        db=db,
        user_email=current_user["email"],
        action="CREATE",
        entity="PAYMENT",
        entity_id=payment_id,
        company_id=company_id
    )

    return response


@router.get("/payments/idempotency")
def get_idempotency_records(
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user),
    company_id: int = Depends(get_current_company)
):
    records = (
        db.query(IdempotencyRecord)
        .filter(
            IdempotencyRecord.company_id
            == company_id
        )
        .order_by(
            IdempotencyRecord.created_at.desc()
        )
        .all()
    )

    return {
        "company_id": company_id,
        "count": len(records),
        "records": [
            {
                "id": record.id,
                "idempotency_key": record.idempotency_key,
                "user_email": record.user_email,
                "created_at": record.created_at
            }
            for record in records
        ]
    }