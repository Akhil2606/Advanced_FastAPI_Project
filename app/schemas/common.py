from pydantic import BaseModel, Field


class CommonRequest(BaseModel):
    request_id: str = Field(
        min_length=1,
        max_length=100
    )