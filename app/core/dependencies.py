from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
import jwt
from app.models.user import User

from app.db.session import get_db
from app.models.token_blacklist import TokenBlacklist


security = HTTPBearer()

SECRET_KEY = "advanced-fastapi-secret-key-for-module-project-2026"
ALGORITHM = "HS256"


def get_database(
    db: Session = Depends(get_db)
) -> Session:
    return db


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_database)
) -> dict:

    token = credentials.credentials

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token is required"
        )

    blacklisted_token = (
        db.query(TokenBlacklist)
        .filter(TokenBlacklist.token == token)
        .first()
    )

    if blacklisted_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked"
        )

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        email = payload.get("sub")

        if not email:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )

        return {
            "username": email,
            "email": email,
            "token": token
        }

    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )


def require_permission(
    permission: str
):
    def permission_dependency(
        current_user: dict = Depends(get_current_user),
        db: Session = Depends(get_database)
    ) -> dict:

        user = (
            db.query(User)
            .filter(
                User.email == current_user["email"]
            )
            .first()
        )

        if not user or not user.role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User has no assigned role"
            )

        has_permission = any(
            item.name == permission
            for item in user.role.permissions
        )

        if not has_permission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Permission denied"
            )

        return current_user

    return permission_dependency


def validate_request_id(
    request_id: str | None = Header(default=None)
) -> str:

    if not request_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X-Request-ID header is required"
        )

    if len(request_id) > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X-Request-ID must not exceed 100 characters"
        )

    return request_id

def get_current_company(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_database)
):
    user = (
        db.query(User)
        .filter(
            User.email == current_user["email"]
        )
        .first()
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User not found"
        )

    if not user.company_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User has no assigned company"
        )

    return user.company_id