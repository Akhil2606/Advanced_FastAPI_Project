from sqlalchemy.orm import Session

from app.models.company import Company
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User


def seed_permissions(db: Session):
    permission_data = [
        (
            "customers:read",
            "View customer records"
        ),
        (
            "customers:write",
            "Create and modify customer records"
        ),
        (
            "customers:delete",
            "Delete customer records"
        ),
        (
            "customers:export",
            "Export customer records"
        )
    ]

    permissions = {}

    for name, description in permission_data:
        permission = (
            db.query(Permission)
            .filter(Permission.name == name)
            .first()
        )

        if not permission:
            permission = Permission(
                name=name,
                description=description
            )

            db.add(permission)
            db.flush()

        permissions[name] = permission

    admin_role = (
        db.query(Role)
        .filter(Role.name == "admin")
        .first()
    )

    if not admin_role:
        admin_role = Role(
            name="admin"
        )

        db.add(admin_role)
        db.flush()

    admin_role.permissions = list(
        permissions.values()
    )

    user_role = (
        db.query(Role)
        .filter(Role.name == "user")
        .first()
    )

    if not user_role:
        user_role = Role(
            name="user"
        )

        db.add(user_role)
        db.flush()

    user_role.permissions = [
        permissions["customers:read"],
        permissions["customers:write"]
    ]

    company = (
        db.query(Company)
        .filter(
            Company.name == "Demo Company"
        )
        .first()
    )

    if not company:
        company = Company(
            name="Demo Company"
        )

        db.add(company)
        db.flush()

    demo_user = (
        db.query(User)
        .filter(
            User.email == "test@example.com"
        )
        .first()
    )

    if not demo_user:
        demo_user = User(
            email="test@example.com",
            role=user_role,
            company_id=company.id
        )

        db.add(demo_user)
    else:
        demo_user.role = user_role
        demo_user.company_id = company.id

    db.commit()