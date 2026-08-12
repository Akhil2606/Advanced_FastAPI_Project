from fastapi import APIRouter, Depends

from sqlalchemy.orm import Session

from app.core.dependencies import (
    get_current_company,
    get_current_user,
    get_database
)

from app.models.customer_history import CustomerHistory


router = APIRouter()


@router.get("/customers/{customer_id}/history")
def get_customer_history(
    customer_id: int,
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user),
    company_id: int = Depends(get_current_company)
):
    history = (
        db.query(CustomerHistory)
        .filter(
            CustomerHistory.customer_id == customer_id,
            CustomerHistory.company_id == company_id
        )
        .order_by(
            CustomerHistory.version.desc()
        )
        .all()
    )

    return {
        "customer_id": customer_id,
        "company_id": company_id,
        "count": len(history),
        "history": [
            {
                "id": item.id,
                "customer_id": item.customer_id,
                "version": item.version,
                "name": item.name,
                "email": item.email,
                "phone": item.phone,
                "age": item.age,
                "city": item.city,
                "company_id": item.company_id,
                "created_at": item.created_at
            }
            for item in history
        ]
    }