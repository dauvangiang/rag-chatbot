from typing import Any, Dict, Optional, Union, Sequence

from sqlalchemy import select, or_, func
from sqlalchemy.orm import Session

from app.core.security import get_password_hash, verify_password
from app.models import Admin
from app.schemas.admin import AdminCreate, AdminUpdate
from .base_service import BaseService
from app.core.exceptions import AuthenticationError


class AdminService(BaseService[Admin, AdminCreate, AdminUpdate]):
    def __init__(self):
        super().__init__(Admin)

    def get_by_id(self, db: Session, *, id: int) -> Optional[Admin]:
        stmt = select(Admin).where(Admin.id == id, Admin.deleted.is_(False))
        return db.scalar(stmt)

    def get_by_email(self, db: Session, *, email: str) -> Optional[Admin]:
        """
        Get an admin by email
        """
        stmt = select(Admin).where(Admin.email == email, Admin.deleted.is_(False))
        return db.scalar(stmt)

    def get_admins(self, db: Session, search: str | None = None, active: bool | None = None, skip: int = 0, limit: int = 100) -> Sequence[Admin]:
        filters = []
        if active is not None:
            filters.append(Admin.is_active.is_(active))
        if search and search.strip():
            search_pattern = f"%{search}%"
            filters.append(
                or_(
                    Admin.name.ilike(search_pattern),
                    Admin.email.ilike(search_pattern),
                )
            )
        filters.append(Admin.deleted.is_(False))

        stmt = (
            select(Admin)
            .where(*filters)
            .order_by(Admin.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return db.scalars(stmt).all()

    def count_admins(self, db: Session, search: str | None = None, active: bool | None = None) -> int:
        filters = []
        if active is not None:
            filters.append(Admin.is_active.is_(active))
        if search and search.strip():
            search_pattern = f"%{search}%"
            filters.append(
                or_(
                    Admin.name.ilike(search_pattern),
                    Admin.email.ilike(search_pattern),
                )
            )
        filters.append(Admin.deleted.is_(False))

        return db.scalar(select(func.count(Admin.id)).where(*filters))

    def create(self, db: Session, *, obj_in: AdminCreate, refresh: bool = True) -> Admin:
        """
        Create a new admin with hashed password
        (commit/rollback handled outside)
        """
        obj_in.password = get_password_hash(obj_in.password)
        return super().create(db=db, obj_in=obj_in, refresh=refresh)

    def update(self, db: Session, *, db_obj: Admin, obj_in: Union[AdminUpdate, Dict[str, Any]], refresh: bool = True) -> Admin:
        """
        Update an admin, hashing the password if it's provided
        (commit/rollback handled outside)
        """
        if isinstance(obj_in, dict):
            update_data = obj_in
        else:
            update_data = obj_in.model_dump(exclude_unset=True)

        if "password" in update_data and update_data["password"]:
            update_data["password"] = get_password_hash(update_data["password"])

        return super().update(db, db_obj=db_obj, obj_in=update_data, refresh=refresh)

    def authenticate(self, db: Session, *, email: str, password: str) -> Optional[Admin]:
        """
        Authenticate an admin by email and password
        """
        admin = self.get_by_email(db, email=email)
        if not admin or not verify_password(password, str(admin.password)):
            raise AuthenticationError("login_failed")
        return admin

    def is_active(self, admin: Admin) -> bool:
        """Check if admin is active"""
        return admin.is_active

    def is_super_admin(self, admin: Admin) -> bool:
        """Check if admin is super admin"""
        return admin.is_super_admin
