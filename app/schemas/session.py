from pydantic import BaseModel


class SessionResponse(BaseModel):
    id: int
    email: str
    session_token: str
    created_at: str
    last_active_at: str
    is_active: bool