from sqlalchemy.orm import Session

from app.models.company import Company
from app.models.customer import Customer


def seed_customers(db: Session):
    company = (
        db.query(Company)
        .filter(Company.name == "Demo Company")
        .first()
    )

    if not company:
        company = Company(
            name="Demo Company"
        )

        db.add(company)
        db.commit()
        db.refresh(company)

    existing_customer = (
        db.query(Customer)
        .filter(
            Customer.company_id == company.id
        )
        .first()
    )

    if existing_customer:
        return

    customers = [
        Customer(
            name="John Doe",
            email="john@example.com",
            phone="9876543210",
            age=30,
            city="Bangalore",
            company_id=company.id
        ),
        Customer(
            name="Jane Smith",
            email="jane@example.com",
            phone="9876543211",
            age=25,
            city="Mumbai",
            company_id=company.id
        ),
        Customer(
            name="Robert Brown",
            email="robert@example.com",
            phone="9876543212",
            age=40,
            city="Bangalore",
            company_id=company.id
        ),
        Customer(
            name="Alice Johnson",
            email="alice@example.com",
            phone="9876543213",
            age=35,
            city="Delhi",
            company_id=company.id
        ),
        Customer(
            name="David Wilson",
            email="david@example.com",
            phone="9876543214",
            age=28,
            city="Chennai",
            company_id=company.id
        )
    ]

    db.add_all(customers)
    db.commit()