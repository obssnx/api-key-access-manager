import argparse

from sqlalchemy import select

import app.db.base  # noqa: F401
from app.core.security import hash_password
from app.db.session import Base, SessionLocal, engine
from app.models.enums import UserRole
from app.models.service import Scope, Service
from app.models.user import User


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    print("Database schema is ready.")


def seed() -> None:
    init_db()
    db = SessionLocal()
    try:
        admin = db.scalar(select(User).where(User.email == "admin@example.com"))
        if not admin:
            admin = User(
                email="admin@example.com",
                full_name="System Admin",
                hashed_password=hash_password("Admin12345!"),
                role=UserRole.ADMIN,
            )
            db.add(admin)

        developer = db.scalar(select(User).where(User.email == "developer@example.com"))
        if not developer:
            developer = User(
                email="developer@example.com",
                full_name="Demo Developer",
                hashed_password=hash_password("Developer12345!"),
                role=UserRole.DEVELOPER,
            )
            db.add(developer)

        billing = db.scalar(select(Service).where(Service.slug == "billing"))
        if not billing:
            billing = Service(
                slug="billing",
                name="Billing Service",
                description="Demo billing service protected by API keys.",
            )
            db.add(billing)
            db.flush()
            db.add_all(
                [
                    Scope(service_id=billing.id, code="read:billing", description="Read billing data."),
                    Scope(service_id=billing.id, code="write:billing", description="Write billing data."),
                ]
            )

        reports = db.scalar(select(Service).where(Service.slug == "reports"))
        if not reports:
            reports = Service(
                slug="reports",
                name="Reports Service",
                description="Demo reports service protected by API keys.",
            )
            db.add(reports)
            db.flush()
            db.add_all(
                [
                    Scope(service_id=reports.id, code="read:reports", description="Read reports."),
                    Scope(service_id=reports.id, code="export:reports", description="Export reports."),
                ]
            )

        db.commit()
        print("Seed data is ready.")
        print("Admin login: admin@example.com / Admin12345!")
        print("Developer login: developer@example.com / Developer12345!")
    finally:
        db.close()


def create_admin(email: str, password: str, full_name: str) -> None:
    init_db()
    db = SessionLocal()
    try:
        exists = db.scalar(select(User).where(User.email == email.lower()))
        if exists:
            raise SystemExit(f"User already exists: {email}")

        user = User(
            email=email.lower(),
            full_name=full_name,
            hashed_password=hash_password(password),
            role=UserRole.ADMIN,
        )
        db.add(user)
        db.commit()
        print(f"Admin created: {email.lower()}")
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="API Key Access Manager CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("init-db", help="Create database tables.")
    subparsers.add_parser("seed", help="Create demo users, services, and scopes.")

    create_admin_parser = subparsers.add_parser("create-admin", help="Create an administrator.")
    create_admin_parser.add_argument("--email", required=True)
    create_admin_parser.add_argument("--password", required=True)
    create_admin_parser.add_argument("--full-name", default="Administrator")

    args = parser.parse_args()

    if args.command == "init-db":
        init_db()
    elif args.command == "seed":
        seed()
    elif args.command == "create-admin":
        create_admin(args.email, args.password, args.full_name)


if __name__ == "__main__":
    main()

