import csv
import io

from fastapi import (
    APIRouter,
    Depends,
    Query,
    UploadFile,
    File
)

from fastapi.responses import StreamingResponse

from sqlalchemy import and_
from sqlalchemy.orm import Session

from app.core.dependencies import (
    get_database,
    require_permission,
    validate_request_id,
    get_current_company,
    get_current_user
)

from app.core.cache import (
    get_cached_customer,
    set_cached_customer,
    invalidate_customer_cache
)

from app.core.audit import create_audit_log

from app.models.customer import Customer

from app.schemas.bulk import BulkCustomerRequest
from app.schemas.duplicate import DuplicateCheckRequest
from app.core.customer_history import save_customer_history



router = APIRouter()


@router.get("/customers")
def get_customers(
    db: Session = Depends(get_database),
    current_user: dict = Depends(
        require_permission("customers:read")
    ),
    company_id: int = Depends(get_current_company),
    request_id: str = Depends(validate_request_id)
):
    customers = (
        db.query(Customer)
        .filter(
            Customer.company_id == company_id
        )
        .all()
    )

    return {
        "version": "v1",
        "request_id": request_id,
        "user": current_user["username"],
        "company_id": company_id,
        "database_connected": db is not None,
        "customers": [
            {
                "id": customer.id,
                "name": customer.name,
                "email": customer.email,
                "phone": customer.phone,
                "age": customer.age,
                "city": customer.city,
                "company_id": customer.company_id
            }
            for customer in customers
        ]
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


@router.get("/customers/filter")
def filter_customers(
    filters: list[str] = Query(
        default=[],
        description=(
            "Filters in the format "
            "field:operator:value. "
            "Example: age:gte:30"
        )
    ),
    db: Session = Depends(get_database),
    current_user: dict = Depends(
        require_permission("customers:read")
    ),
    company_id: int = Depends(get_current_company),
    request_id: str = Depends(validate_request_id)
):
    allowed_fields = {
        "id": Customer.id,
        "name": Customer.name,
        "email": Customer.email,
        "phone": Customer.phone,
        "age": Customer.age,
        "city": Customer.city
    }

    allowed_operators = {
        "eq",
        "ne",
        "gt",
        "gte",
        "lt",
        "lte",
        "contains",
        "startswith",
        "endswith"
    }

    conditions = []

    for filter_item in filters:
        parts = filter_item.split(":", 2)

        if len(parts) != 3:
            return {
                "error": (
                    f"Invalid filter '{filter_item}'. "
                    "Use field:operator:value"
                )
            }

        field_name, operator, value = parts

        if field_name not in allowed_fields:
            return {
                "error": f"Unsupported field: {field_name}"
            }

        if operator not in allowed_operators:
            return {
                "error": f"Unsupported operator: {operator}"
            }

        column = allowed_fields[field_name]

        if field_name in {"id", "age"}:
            try:
                value = int(value)
            except ValueError:
                return {
                    "error": (
                        f"Value for {field_name} "
                        "must be an integer"
                    )
                }

        if operator == "eq":
            conditions.append(column == value)

        elif operator == "ne":
            conditions.append(column != value)

        elif operator == "gt":
            conditions.append(column > value)

        elif operator == "gte":
            conditions.append(column >= value)

        elif operator == "lt":
            conditions.append(column < value)

        elif operator == "lte":
            conditions.append(column <= value)

        elif operator == "contains":
            conditions.append(column.contains(value))

        elif operator == "startswith":
            conditions.append(column.startswith(value))

        elif operator == "endswith":
            conditions.append(column.endswith(value))

    query = (
        db.query(Customer)
        .filter(
            Customer.company_id == company_id
        )
    )

    if conditions:
        query = query.filter(
            and_(*conditions)
        )

    customers = query.all()

    return {
        "version": "v1",
        "request_id": request_id,
        "company_id": company_id,
        "filters": filters,
        "count": len(customers),
        "customers": [
            {
                "id": customer.id,
                "name": customer.name,
                "email": customer.email,
                "phone": customer.phone,
                "age": customer.age,
                "city": customer.city,
                "company_id": customer.company_id
            }
            for customer in customers
        ]
    }


@router.get("/customers/search")
def search_customers(
    keyword: str | None = Query(
        default=None,
        description="Search customer name, email, or city"
    ),
    city: str | None = Query(
        default=None,
        description="Filter by city"
    ),
    min_age: int | None = Query(
        default=None,
        ge=0,
        description="Minimum customer age"
    ),
    max_age: int | None = Query(
        default=None,
        ge=0,
        description="Maximum customer age"
    ),
    sort_by: str = Query(
        default="id",
        description="Sort field: id, name, age, city, email"
    ),
    sort_order: str = Query(
        default="asc",
        description="Sort order: asc or desc"
    ),
    page: int = Query(
        default=1,
        ge=1
    ),
    page_size: int = Query(
        default=10,
        ge=1,
        le=100
    ),
    db: Session = Depends(get_database),
    current_user: dict = Depends(
        require_permission("customers:read")
    ),
    company_id: int = Depends(get_current_company),
    request_id: str = Depends(validate_request_id)
):
    allowed_sort_fields = {
        "id": Customer.id,
        "name": Customer.name,
        "email": Customer.email,
        "age": Customer.age,
        "city": Customer.city
    }

    if sort_by not in allowed_sort_fields:
        return {
            "error": (
                f"Invalid sort field '{sort_by}'. "
                "Allowed fields: id, name, email, age, city"
            )
        }

    if sort_order not in {"asc", "desc"}:
        return {
            "error": "sort_order must be 'asc' or 'desc'"
        }

    if (
        min_age is not None
        and max_age is not None
        and min_age > max_age
    ):
        return {
            "error": "min_age cannot be greater than max_age"
        }

    query = (
        db.query(Customer)
        .filter(
            Customer.company_id == company_id
        )
    )

    if keyword:
        keyword_value = f"%{keyword}%"

        query = query.filter(
            (Customer.name.ilike(keyword_value))
            | (Customer.email.ilike(keyword_value))
            | (Customer.city.ilike(keyword_value))
        )

    if city:
        query = query.filter(
            Customer.city.ilike(city)
        )

    if min_age is not None:
        query = query.filter(
            Customer.age >= min_age
        )

    if max_age is not None:
        query = query.filter(
            Customer.age <= max_age
        )

    sort_column = allowed_sort_fields[sort_by]

    if sort_order == "desc":
        query = query.order_by(
            sort_column.desc()
        )
    else:
        query = query.order_by(
            sort_column.asc()
        )

    total_records = query.count()

    offset = (page - 1) * page_size

    customers = (
        query
        .offset(offset)
        .limit(page_size)
        .all()
    )

    total_pages = (
        (total_records + page_size - 1) // page_size
        if total_records > 0
        else 0
    )

    return {
        "version": "v1",
        "request_id": request_id,
        "company_id": company_id,
        "search": {
            "keyword": keyword,
            "city": city,
            "min_age": min_age,
            "max_age": max_age
        },
        "sorting": {
            "sort_by": sort_by,
            "sort_order": sort_order
        },
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total_records": total_records,
            "total_pages": total_pages
        },
        "customers": [
            {
                "id": customer.id,
                "name": customer.name,
                "email": customer.email,
                "phone": customer.phone,
                "age": customer.age,
                "city": customer.city,
                "company_id": customer.company_id
            }
            for customer in customers
        ]
    }


@router.post("/customers/bulk")
def bulk_create_customers(
    request: BulkCustomerRequest,
    db: Session = Depends(get_database),
    current_user: dict = Depends(
        require_permission("customers:write")
    ),
    company_id: int = Depends(get_current_company),
    request_id: str = Depends(validate_request_id)
):
    emails = [
        customer.email
        for customer in request.customers
    ]

    phones = [
        customer.phone
        for customer in request.customers
    ]

    if len(emails) != len(set(emails)):
        return {
            "error": "Duplicate email addresses found in request"
        }

    if len(phones) != len(set(phones)):
        return {
            "error": "Duplicate phone numbers found in request"
        }

    existing_customers = (
        db.query(Customer)
        .filter(
            Customer.company_id == company_id,
            (
                (Customer.email.in_(emails))
                | (Customer.phone.in_(phones))
            )
        )
        .all()
    )

    existing_emails = {
        customer.email
        for customer in existing_customers
        if customer.email in emails
    }

    existing_phones = {
        customer.phone
        for customer in existing_customers
        if customer.phone in phones
    }

    if existing_emails or existing_phones:
        return {
            "error": "Duplicate customers already exist",
            "existing_emails": list(existing_emails),
            "existing_phones": list(existing_phones)
        }

    customers = [
        Customer(
            name=customer.name,
            email=customer.email,
            phone=customer.phone,
            age=customer.age,
            city=customer.city,
            company_id=company_id
        )
        for customer in request.customers
    ]

    try:
        db.add_all(customers)
        db.commit()

        for customer in customers:
            db.refresh(customer)

    except Exception:
        db.rollback()
        raise

    return {
        "message": "Customers created successfully",
        "request_id": request_id,
        "company_id": company_id,
        "created_count": len(customers),
        "customers": [
            {
                "id": customer.id,
                "name": customer.name,
                "email": customer.email,
                "phone": customer.phone,
                "age": customer.age,
                "city": customer.city,
                "company_id": customer.company_id
            }
            for customer in customers
        ]
    }


@router.post("/customers/duplicate-check")
def check_duplicate_customer(
    request: DuplicateCheckRequest,
    db: Session = Depends(get_database),
    current_user: dict = Depends(
        require_permission("customers:read")
    ),
    company_id: int = Depends(get_current_company),
    request_id: str = Depends(validate_request_id)
):
    if not any([
        request.email,
        request.phone,
        request.name and request.city
    ]):
        return {
            "error": (
                "Provide email, phone, or both name and city"
            )
        }

    conditions = []

    if request.email:
        conditions.append(
            Customer.email == request.email
        )

    if request.phone:
        conditions.append(
            Customer.phone == request.phone
        )

    if request.name and request.city:
        conditions.append(
            (Customer.name == request.name)
            & (Customer.city == request.city)
        )

    duplicates = (
        db.query(Customer)
        .filter(
            Customer.company_id == company_id,
            and_(*conditions)
        )
        .all()
    )

    return {
        "request_id": request_id,
        "company_id": company_id,
        "duplicate_found": len(duplicates) > 0,
        "duplicate_count": len(duplicates),
        "customers": [
            {
                "id": customer.id,
                "name": customer.name,
                "email": customer.email,
                "phone": customer.phone,
                "age": customer.age,
                "city": customer.city,
                "company_id": customer.company_id
            }
            for customer in duplicates
        ]
    }


@router.post("/customers/import")
def import_customers(
    file: UploadFile = File(...),
    db: Session = Depends(get_database),
    current_user: dict = Depends(
        require_permission("customers:write")
    ),
    company_id: int = Depends(get_current_company),
    request_id: str = Depends(validate_request_id)
):
    if not file.filename:
        return {
            "error": "CSV file is required"
        }

    if not file.filename.lower().endswith(".csv"):
        return {
            "error": "Only CSV files are allowed"
        }

    content = file.file.read()

    if not content:
        return {
            "error": "CSV file is empty"
        }

    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        return {
            "error": "CSV file must use UTF-8 encoding"
        }

    reader = csv.DictReader(
        io.StringIO(text)
    )

    required_columns = {
        "name",
        "email",
        "phone",
        "age",
        "city"
    }

    if not reader.fieldnames:
        return {
            "error": "CSV file must contain a header row"
        }

    missing_columns = (
        required_columns - set(reader.fieldnames)
    )

    if missing_columns:
        return {
            "error": "Missing required columns",
            "missing_columns": list(missing_columns)
        }

    rows = list(reader)

    if not rows:
        return {
            "error": "CSV file contains no customer records"
        }

    emails = []
    phones = []
    valid_customers = []
    validation_errors = []

    for row_number, row in enumerate(rows, start=2):
        try:
            name = (row.get("name") or "").strip()
            email = (
                (row.get("email") or "")
                .strip()
                .lower()
            )
            phone = (row.get("phone") or "").strip()
            age_value = (row.get("age") or "").strip()
            city = (row.get("city") or "").strip()

            if not name:
                raise ValueError("name is required")

            if not email:
                raise ValueError("email is required")

            if not phone:
                raise ValueError("phone is required")

            if not age_value:
                raise ValueError("age is required")

            if not city:
                raise ValueError("city is required")

            age = int(age_value)

            if age < 0 or age > 120:
                raise ValueError(
                    "age must be between 0 and 120"
                )

            if len(phone) < 10 or len(phone) > 20:
                raise ValueError(
                    "phone must contain between "
                    "10 and 20 characters"
                )

            emails.append(email)
            phones.append(phone)

            valid_customers.append(
                Customer(
                    name=name,
                    email=email,
                    phone=phone,
                    age=age,
                    city=city,
                    company_id=company_id
                )
            )

        except (ValueError, TypeError) as error:
            validation_errors.append(
                {
                    "row": row_number,
                    "error": str(error)
                }
            )

    if validation_errors:
        return {
            "error": "CSV validation failed",
            "validation_errors": validation_errors
        }

    duplicate_emails = {
        email
        for email in emails
        if emails.count(email) > 1
    }

    duplicate_phones = {
        phone
        for phone in phones
        if phones.count(phone) > 1
    }

    if duplicate_emails or duplicate_phones:
        return {
            "error": "Duplicate records found in CSV",
            "duplicate_emails": list(duplicate_emails),
            "duplicate_phones": list(duplicate_phones)
        }

    existing_customers = (
        db.query(Customer)
        .filter(
            Customer.company_id == company_id,
            (
                (Customer.email.in_(emails))
                | (Customer.phone.in_(phones))
            )
        )
        .all()
    )

    existing_emails = {
        customer.email
        for customer in existing_customers
        if customer.email in emails
    }

    existing_phones = {
        customer.phone
        for customer in existing_customers
        if customer.phone in phones
    }

    if existing_emails or existing_phones:
        return {
            "error": "Some customers already exist",
            "existing_emails": list(existing_emails),
            "existing_phones": list(existing_phones)
        }

    try:
        db.add_all(valid_customers)
        db.commit()

        for customer in valid_customers:
            db.refresh(customer)

            create_audit_log(
                db=db,
                user_email=current_user["email"],
                action="CREATE",
                entity="CUSTOMER",
                entity_id=str(customer.id),
                company_id=company_id
            )

    except Exception:
        db.rollback()
        raise

    return {
        "message": "CSV imported successfully",
        "request_id": request_id,
        "company_id": company_id,
        "filename": file.filename,
        "total_rows": len(rows),
        "imported_count": len(valid_customers),
        "customers": [
            {
                "id": customer.id,
                "name": customer.name,
                "email": customer.email,
                "phone": customer.phone,
                "age": customer.age,
                "city": customer.city,
                "company_id": customer.company_id
            }
            for customer in valid_customers
        ]
    }


@router.get("/customers/export")
def export_customers(
    keyword: str | None = Query(
        default=None,
        description="Search customer name, email, or city"
    ),
    city: str | None = Query(
        default=None,
        description="Filter by city"
    ),
    min_age: int | None = Query(
        default=None,
        ge=0,
        description="Minimum customer age"
    ),
    max_age: int | None = Query(
        default=None,
        ge=0,
        description="Maximum customer age"
    ),
    sort_by: str = Query(
        default="id",
        description="Sort field: id, name, email, age, city"
    ),
    sort_order: str = Query(
        default="asc",
        description="Sort order: asc or desc"
    ),
    db: Session = Depends(get_database),
    current_user: dict = Depends(
        require_permission("customers:export")
    ),
    company_id: int = Depends(get_current_company),
    request_id: str = Depends(validate_request_id)
):
    allowed_sort_fields = {
        "id": Customer.id,
        "name": Customer.name,
        "email": Customer.email,
        "age": Customer.age,
        "city": Customer.city
    }

    if sort_by not in allowed_sort_fields:
        return {
            "error": (
                f"Invalid sort field '{sort_by}'. "
                "Allowed fields: id, name, email, age, city"
            )
        }

    if sort_order not in {"asc", "desc"}:
        return {
            "error": "sort_order must be 'asc' or 'desc'"
        }

    if (
        min_age is not None
        and max_age is not None
        and min_age > max_age
    ):
        return {
            "error": "min_age cannot be greater than max_age"
        }

    query = (
        db.query(Customer)
        .filter(
            Customer.company_id == company_id
        )
    )

    if keyword:
        keyword_value = f"%{keyword}%"

        query = query.filter(
            (Customer.name.ilike(keyword_value))
            | (Customer.email.ilike(keyword_value))
            | (Customer.city.ilike(keyword_value))
        )

    if city:
        query = query.filter(
            Customer.city.ilike(city)
        )

    if min_age is not None:
        query = query.filter(
            Customer.age >= min_age
        )

    if max_age is not None:
        query = query.filter(
            Customer.age <= max_age
        )

    sort_column = allowed_sort_fields[sort_by]

    if sort_order == "desc":
        query = query.order_by(
            sort_column.desc()
        )
    else:
        query = query.order_by(
            sort_column.asc()
        )

    customers = query.all()

    output = io.StringIO()

    writer = csv.writer(output)

    writer.writerow([
        "id",
        "name",
        "email",
        "phone",
        "age",
        "city",
        "company_id"
    ])

    for customer in customers:
        writer.writerow([
            customer.id,
            customer.name,
            customer.email,
            customer.phone,
            customer.age,
            customer.city,
            customer.company_id
        ])

    output.seek(0)

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": (
                "attachment; filename=customers_export.csv"
            ),
            "X-Request-ID": request_id
        }
    )

@router.put("/customers/{customer_id}")
def update_customer(
    customer_id: int,
    name: str | None = None,
    email: str | None = None,
    phone: str | None = None,
    age: int | None = None,
    city: str | None = None,
    db: Session = Depends(get_database),
    current_user: dict = Depends(
        require_permission("customers:write")
    ),
    company_id: int = Depends(get_current_company),
    request_id: str = Depends(validate_request_id)
):
    customer = (
        db.query(Customer)
        .filter(
            Customer.id == customer_id,
            Customer.company_id == company_id
        )
        .first()
    )

    if not customer:
        return {
            "error": "Customer not found"
        }

    save_customer_history(
        db=db,
        customer=customer
    )

    if name is not None:
        customer.name = name

    if email is not None:
        customer.email = email

    if phone is not None:
        customer.phone = phone

    if age is not None:
        customer.age = age

    if city is not None:
        customer.city = city

    db.commit()
    db.refresh(customer)

    invalidate_customer_cache(
        customer_id=customer.id,
        company_id=company_id
    )

    create_audit_log(
        db=db,
        user_email=current_user["email"],
        action="UPDATE",
        entity="CUSTOMER",
        entity_id=str(customer.id),
        company_id=company_id
    )

    return {
        "message": "Customer updated successfully",
        "request_id": request_id,
        "customer": {
            "id": customer.id,
            "name": customer.name,
            "email": customer.email,
            "phone": customer.phone,
            "age": customer.age,
            "city": customer.city,
            "company_id": customer.company_id
        }
    }

@router.get("/customers/{customer_id}")
def get_customer(
    customer_id: int,
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user),
    company_id: int = Depends(get_current_company)
):
    cached_customer = get_cached_customer(
        customer_id=customer_id,
        company_id=company_id
    )

    if cached_customer:
        return {
            "source": "cache",
            "customer": cached_customer
        }

    customer = (
        db.query(Customer)
        .filter(
            Customer.id == customer_id,
            Customer.company_id == company_id
        )
        .first()
    )

    if not customer:
        return {
            "error": "Customer not found"
        }

    customer_data = {
        "id": customer.id,
        "name": customer.name,
        "email": customer.email,
        "phone": customer.phone,
        "age": customer.age,
        "city": customer.city,
        "company_id": customer.company_id
    }

    set_cached_customer(
        customer_id=customer.id,
        company_id=company_id,
        customer_data=customer_data
    )

    return {
        "source": "database",
        "customer": customer_data
    }