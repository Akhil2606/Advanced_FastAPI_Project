from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.models.customer_history import CustomerHistory


def save_customer_history(
    db: Session,
    customer: Customer
):
    latest_history = (
        db.query(CustomerHistory)
        .filter(
            CustomerHistory.customer_id == customer.id,
            CustomerHistory.company_id == customer.company_id
        )
        .order_by(
            CustomerHistory.version.desc()
        )
        .first()
    )

    next_version = (
        latest_history.version + 1
        if latest_history
        else 1
    )

    history = CustomerHistory(
        customer_id=customer.id,
        version=next_version,
        name=customer.name,
        email=customer.email,
        phone=customer.phone,
        age=customer.age,
        city=customer.city,
        company_id=customer.company_id
    )

    db.add(history)

    return history