import secrets
from datetime import datetime

from fastapi import APIRouter, Depends

from app.auth.otp import (
    create_access_token,
    create_otp,
    verify_otp
)

from app.core.audit import create_audit_log

from app.core.dependencies import get_current_user

from app.db.session import SessionLocal

from app.models.session import UserSession
from app.models.token_blacklist import TokenBlacklist

from app.schemas.otp import (
    OTPRequest,
    OTPVerifyRequest
)


router = APIRouter()


@router.post("/auth/request-otp")
def request_otp(
    request: OTPRequest
):
    create_otp(request.email)

    return {
        "message": "OTP generated successfully",
        "email": request.email
    }


@router.post("/auth/verify-otp")
def verify_otp_code(
    request: OTPVerifyRequest
):
    is_valid = verify_otp(
        request.email,
        request.otp
    )

    if not is_valid:
        return {
            "authenticated": False,
            "message": "Invalid or expired OTP"
        }

    access_token = create_access_token(
        request.email
    )

    session_token = secrets.token_urlsafe(32)

    db = SessionLocal()

    try:
        user_session = UserSession(
            email=request.email,
            session_token=session_token
        )

        db.add(user_session)
        db.commit()
        db.refresh(user_session)

        session_id = user_session.id

        create_audit_log(
            db=db,
            user_email=request.email,
            action="LOGIN",
            entity="AUTH",
            entity_id=None
        )

    finally:
        db.close()

    return {
        "authenticated": True,
        "message": "OTP verified successfully",
        "access_token": access_token,
        "token_type": "bearer",
        "session_id": session_id,
        "session_token": session_token
    }


@router.post("/auth/logout")
def logout(
    current_user: dict = Depends(get_current_user)
):
    db = SessionLocal()

    try:
        token = current_user["token"]

        existing_blacklist_entry = (
            db.query(TokenBlacklist)
            .filter(
                TokenBlacklist.token == token
            )
            .first()
        )

        if not existing_blacklist_entry:
            blacklist_entry = TokenBlacklist(
                token=token,
                blacklisted_at=datetime.utcnow()
            )

            db.add(blacklist_entry)

        session = (
            db.query(UserSession)
            .filter(
                UserSession.email == current_user["email"],
                UserSession.is_active == 1
            )
            .order_by(
                UserSession.created_at.desc()
            )
            .first()
        )

        if session:
            session.is_active = 0

        db.commit()

        create_audit_log(
            db=db,
            user_email=current_user["email"],
            action="LOGOUT",
            entity="AUTH",
            entity_id=None
        )

    finally:
        db.close()

    return {
        "message": "Logout successful",
        "email": current_user["email"]
    }