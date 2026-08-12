import random
import time
import uuid
from datetime import datetime, timedelta, timezone

import jwt


SECRET_KEY = "advanced-fastapi-secret-key-for-module-project-2026"
ALGORITHM = "HS256"

OTP_EXPIRATION_SECONDS = 300
ACCESS_TOKEN_EXPIRATION_MINUTES = 30


otp_store: dict[str, dict] = {}


def generate_otp() -> str:
    return str(random.randint(100000, 999999))


def create_otp(email: str) -> str:
    otp = generate_otp()

    otp_store[email] = {
        "otp": otp,
        "expires_at": time.time() + OTP_EXPIRATION_SECONDS
    }

    print(
        f"OTP for {email}: {otp}"
    )

    return otp


def verify_otp(email: str, otp: str) -> bool:
    stored_otp = otp_store.get(email)

    if not stored_otp:
        return False

    if time.time() > stored_otp["expires_at"]:
        otp_store.pop(email, None)
        return False

    if stored_otp["otp"] != otp:
        return False

    otp_store.pop(email, None)

    return True


def create_access_token(email: str) -> str:
    now = datetime.now(timezone.utc)

    payload = {
        "sub": email,
        "type": "access",
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": now + timedelta(
            minutes=ACCESS_TOKEN_EXPIRATION_MINUTES
        )
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )