from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy.orm import Session

from app.core.dependencies import (
    get_current_user,
    get_database
)

from app.models.session import UserSession


router = APIRouter()


@router.get("/sessions")
def get_active_sessions(
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user)
):
    sessions = (
        db.query(UserSession)
        .filter(
            UserSession.email == current_user["username"],
            UserSession.is_active == 1
        )
        .order_by(
            UserSession.created_at.desc()
        )
        .all()
    )

    return {
        "email": current_user["username"],
        "active_sessions": [
            {
                "id": session.id,
                "session_token": session.session_token,
                "created_at": session.created_at,
                "last_active_at": session.last_active_at,
                "is_active": bool(session.is_active)
            }
            for session in sessions
        ]
    }


@router.delete("/sessions/{session_id}")
def revoke_session(
    session_id: int,
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user)
):
    session = (
        db.query(UserSession)
        .filter(
            UserSession.id == session_id,
            UserSession.email == current_user["username"],
            UserSession.is_active == 1
        )
        .first()
    )

    if not session:
        raise HTTPException(
            status_code=404,
            detail="Active session not found"
        )

    session.is_active = 0

    db.commit()

    return {
        "message": "Session revoked successfully",
        "session_id": session_id
    }