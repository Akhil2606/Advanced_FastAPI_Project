from pydantic import BaseModel, EmailStr


class DuplicateCheckRequest(BaseModel):
    email: EmailStr | None = None
    phone: str | None = None
    name: str | None = None
    city: str | None = None