#!/usr/bin/env python3
"""
Initialize database with sample data
"""
from app.core.database import SessionLocal, engine
from app.core.database import Base
from app.services.admin_service import AdminService
from app.schemas.admin import AdminCreate


def init_db():
    # Create tables
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    admin_service = AdminService()

    # Create superadmin
    super_admin = admin_service.get_by_email(db, email="admin@gmail.com")
    if not super_admin:
        super_admin_in = AdminCreate(
            email="admin@gmail.com",
            name="Administrator",
            password="admin123",
            is_active=True,
            is_super_admin=True,
        )
        super_admin = admin_service.create(db, obj_in=super_admin_in)
        print(f"✅ Super_admin created with id = {super_admin.id}")

    # Create sample admin
    admin = admin_service.get_by_email(db, email="admin@gmail.com")
    if not admin:
        admin_in = AdminCreate(
            email="admin@gmail.com",
            name="Admin",
            password="admin123",
        )
        admin = admin_service.create(db, obj_in=admin_in)
        print(f"✅ Sample admin created with id = {admin.id}")

    db.commit()
    db.close()
    print("🎉 Database initialization completed!")


if __name__ == "__main__":
    init_db()
