from fastapi import APIRouter, Depends

from sqlalchemy.orm import Session

from app.core.dependencies import (
    get_database,
    get_current_user,
    require_permission,
    validate_request_id
)


router = APIRouter()


@router.get("/customers")
def get_customers(
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user),
    request_id: str = Depends(validate_request_id)
):
    return {
        "api_version": "v2",
        "request_id": request_id,
        "user": current_user["username"],
        "database_connected": db is not None,
        "data": {
            "customers": [
                {
                    "customer_id": 1,
                    "full_name": "John Doe",
                    "contact": {
                        "email": "john@example.com"
                    }
                },
                {
                    "customer_id": 2,
                    "full_name": "Jane Smith",
                    "contact": {
                        "email": "jane@example.com"
                    }
                }
            ]
        }
    }


@router.post("/customers")
def create_customer(
    current_user: dict = Depends(
        require_permission("customers:write")
    )
):
    return {
        "message": "Customer created successfully",
        "user": current_user["username"]
    }