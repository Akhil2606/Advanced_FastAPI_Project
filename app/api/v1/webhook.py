import json
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Header

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import create_audit_log

from app.core.dependencies import (
    get_current_company,
    get_current_user,
    get_database
)

from app.models.webhook_event import WebhookEvent


router = APIRouter()


def process_webhook_event(
    event: WebhookEvent
):
    payload = json.loads(event.payload)

    if payload.get("force_failure") is True:
        raise Exception("Webhook processing failed")

    return True


@router.post("/webhooks")
def receive_webhook(
    event_id: str = Header(
        ...,
        alias="X-Event-ID"
    ),
    event_type: str = Header(
        ...,
        alias="X-Event-Type"
    ),
    payload: dict = None,
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user),
    company_id: int = Depends(get_current_company)
):
    if payload is None:
        payload = {}

    existing_event = (
        db.query(WebhookEvent)
        .filter(
            WebhookEvent.event_id == event_id
        )
        .first()
    )

    if existing_event:
        return {
            "message": "Webhook event already processed",
            "event_id": event_id,
            "event_type": existing_event.event_type,
            "status": existing_event.status,
            "retry_count": existing_event.retry_count,
            "duplicate": True
        }

    webhook_event = WebhookEvent(
        event_id=event_id,
        event_type=event_type,
        payload=json.dumps(payload),
        status="PENDING",
        retry_count=0
    )

    try:
        db.add(webhook_event)
        db.commit()
        db.refresh(webhook_event)

    except IntegrityError:
        db.rollback()

        existing_event = (
            db.query(WebhookEvent)
            .filter(
                WebhookEvent.event_id == event_id
            )
            .first()
        )

        if existing_event:
            return {
                "message": "Webhook event already processed",
                "event_id": event_id,
                "event_type": existing_event.event_type,
                "status": existing_event.status,
                "retry_count": existing_event.retry_count,
                "duplicate": True
            }

        raise

    try:
        process_webhook_event(webhook_event)

        webhook_event.status = "PROCESSED"
        webhook_event.next_retry_at = None

        db.commit()

    except Exception:
        webhook_event.status = "FAILED"
        webhook_event.retry_count = 1
        webhook_event.next_retry_at = (
            datetime.utcnow() + timedelta(minutes=1)
        )

        db.commit()

    create_audit_log(
        db=db,
        user_email=current_user["email"],
        action="CREATE",
        entity="WEBHOOK",
        entity_id=str(webhook_event.id),
        company_id=company_id
    )

    return {
        "message": "Webhook received",
        "event_id": webhook_event.event_id,
        "event_type": webhook_event.event_type,
        "status": webhook_event.status,
        "retry_count": webhook_event.retry_count,
        "next_retry_at": webhook_event.next_retry_at,
        "duplicate": False
    }


@router.post("/webhooks/{event_id}/retry")
def retry_webhook(
    event_id: str,
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user),
    company_id: int = Depends(get_current_company)
):
    webhook_event = (
        db.query(WebhookEvent)
        .filter(
            WebhookEvent.event_id == event_id
        )
        .first()
    )

    if not webhook_event:
        return {
            "error": "Webhook event not found"
        }

    if webhook_event.status == "PROCESSED":
        return {
            "message": "Webhook already processed",
            "event_id": event_id,
            "status": "PROCESSED"
        }

    if webhook_event.status != "FAILED":
        return {
            "error": "Only failed webhooks can be retried"
        }

    try:
        process_webhook_event(webhook_event)

        webhook_event.status = "PROCESSED"
        webhook_event.next_retry_at = None

        db.commit()

        create_audit_log(
            db=db,
            user_email=current_user["email"],
            action="UPDATE",
            entity="WEBHOOK",
            entity_id=str(webhook_event.id),
            company_id=company_id
        )

        return {
            "message": "Webhook retry successful",
            "event_id": event_id,
            "status": webhook_event.status,
            "retry_count": webhook_event.retry_count
        }

    except Exception:
        webhook_event.retry_count += 1

        webhook_event.next_retry_at = (
            datetime.utcnow() + timedelta(
                minutes=webhook_event.retry_count
            )
        )

        webhook_event.status = "FAILED"

        db.commit()

        return {
            "message": "Webhook retry failed",
            "event_id": event_id,
            "status": webhook_event.status,
            "retry_count": webhook_event.retry_count,
            "next_retry_at": webhook_event.next_retry_at
        }


@router.get("/webhooks")
def get_webhook_events(
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user),
    company_id: int = Depends(get_current_company)
):
    events = (
        db.query(WebhookEvent)
        .order_by(
            WebhookEvent.created_at.desc()
        )
        .all()
    )

    return {
        "count": len(events),
        "events": [
            {
                "id": event.id,
                "event_id": event.event_id,
                "event_type": event.event_type,
                "status": event.status,
                "retry_count": event.retry_count,
                "next_retry_at": event.next_retry_at,
                "created_at": event.created_at
            }
            for event in events
        ]
    }