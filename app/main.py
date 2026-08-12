from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.routes import router as v1_router
from app.api.v2.routes import router as v2_router

from app.db.base import Base
from app.db.session import engine, SessionLocal
from app.db.seed import seed_customers


from app.jobs.scheduler import start_scheduler, stop_scheduler


from app.models.customer import Customer
from app.models.session import UserSession
from app.models.token_blacklist import TokenBlacklist
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User
from app.models.company import Company
from app.models.audit_log import AuditLog
from app.db.permission_seed import seed_permissions
from app.models.customer_history import CustomerHistory
from app.models.approval import ApprovalRequest
from app.models.booking import Booking
from app.models.inventory import Inventory
from app.models.inventory_reservation import InventoryReservation
from app.models.idempotency import IdempotencyRecord
from app.models.webhook_event import WebhookEvent
from app.core.logging_config import setup_logging
from app.middleware.request_logging import request_logging_middleware



from app.api.v1.auth import router as auth_router
from app.api.v1.sessions import router as sessions_router
from app.api.v1.audit import router as audit_router
from app.api.v1.history import router as history_router
from app.api.v1.approval import router as approval_router
from app.api.v1.booking import router as booking_router
from app.api.v1.inventory import router as inventory_router
from app.api.v1.payment import router as payment_router
from app.api.v1.webhook import router as webhook_router
from app.api.v1.external import router as external_router
from app.api.v1.health import router as health_router
from app.api.v1.queue import router as queue_router


Base.metadata.create_all(bind=engine)


db = SessionLocal()

try:
    seed_customers(db)
    seed_permissions(db)
finally:
    db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()

    yield

    stop_scheduler()

    setup_logging()


app = FastAPI(
    title="Advanced FastAPI Project",
    version="1.0.0",
    lifespan=lifespan
)

app.middleware("http")(
    request_logging_middleware
)

app.include_router(
    auth_router,
    prefix="/api/v1",
    tags=["OTP Authentication"]
)

app.include_router(
    sessions_router,
    prefix="/api/v1",
    tags=["Session Management"]
)

app.include_router(
    v1_router,
    prefix="/api/v1",
    tags=["API V1"]
)

app.include_router(
    v2_router,
    prefix="/api/v2",
    tags=["API V2"]
)

app.include_router(
    audit_router,
    prefix="/api/v1",
    tags=["Audit Logging"]
)

app.include_router(
    history_router,
    prefix="/api/v1",
    tags=["Version History"]
)

app.include_router(
    approval_router,
    prefix="/api/v1",
    tags=["Approval Workflow"]
)

app.include_router(
    booking_router,
    prefix="/api/v1",
    tags=["Concurrent Booking"]
)

app.include_router(
    inventory_router,
    prefix="/api/v1",
    tags=["Inventory Reservation"]
)

app.include_router(
    payment_router,
    prefix="/api/v1",
    tags=["Idempotency"]
)

app.include_router(
    webhook_router,
    prefix="/api/v1",
    tags=["Webhook Receiver"]
)

app.include_router(
    external_router,
    prefix="/api/v1",
    tags=["External API Integration"]
)

app.include_router(
    health_router,
    prefix="/api/v1",
    tags=["Service Health Monitoring"]
)

app.include_router(
    queue_router,
    prefix="/api/v1",
    tags=["Queue Processing"]
)

@app.get("/")
def root():
    return {
        "message": "Advanced FastAPI Project is running"
    }