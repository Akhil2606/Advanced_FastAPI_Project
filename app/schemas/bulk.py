from pydantic import BaseModel, EmailStr, Field


class BulkCustomerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    phone: str = Field(min_length=10, max_length=20)
    age: int = Field(ge=0, le=120)
    city: str = Field(min_length=1, max_length=100)


class BulkCustomerRequest(BaseModel):
    customers: list[BulkCustomerCreate] = Field(
        min_length=1
    )