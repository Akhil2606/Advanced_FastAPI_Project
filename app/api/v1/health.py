import httpx

from fastapi import APIRouter, Depends, Header

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.dependencies import get_database


router = APIRouter()


@router.get("/health")
def health_check(
    request_id: str | None = Header(
        default=None,
        alias="X-Request-ID"
    ),
    db: Session = Depends(get_database)
):
    database_status = "UP"
    external_service_status = "UP"

    try:
        db.execute(text("SELECT 1"))
    except Exception:
        database_status = "DOWN"

    try:
        response = httpx.get(
            "https://jsonplaceholder.typicode.com/users/1",
            timeout=5.0
        )

        if response.status_code != 200:
            external_service_status = "DOWN"

    except Exception:
        external_service_status = "DOWN"

    overall_status = "UP"

    if (
        database_status == "DOWN"
        or external_service_status == "DOWN"
    ):
        overall_status = "DEGRADED"

    return {
        "status": overall_status,
        "request_id": request_id,
        "services": {
            "database": database_status,
            "external_service": external_service_status
        }
    }