from datetime import timedelta
from typing import Optional
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token
from app.models import Admin
from app.models import User
from .admin_service import AdminService
from .organization_service import OrganizationService
from .user_service import UserService
from ..models.organization import Organization
from ..schemas import AdminCreate


class AuthService:
    def __init__(self):
        self.admin_service = AdminService()
        self.user_service = UserService()
        self.org_service = OrganizationService()

    def authenticate_admin(self, db: Session, *, email: str, password: str) -> Optional[Admin]:
        """
        Authenticate a user by email and password
        """
        return self.admin_service.authenticate(db, email=email, password=password)

    def authenticate(self, db: Session, *, email: str, password: str) -> Optional[User]:
        """
        Authenticate a user by email and password
        """
        return self.user_service.authenticate(db, email=email, password=password)

    def authenticate_org(self, db: Session, *, email: str, password: str) -> Optional[Organization]:
        return self.org_service.authenticate(db, email=email, password=password)

    def create_access_token(self, obj_id: int, role: str) -> str:
        """
        Create access token for user
        """
        expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        return create_access_token(obj_id, role=role, expires_delta=expires_delta)

    def register_new_admin(self, db: Session, *, email: str, password: str, name: Optional[str] = None) -> Admin:
        """
        Register a new user
        """
        # Check if user exists
        existing_admin = self.admin_service.get_by_email(db, email=email)
        if existing_admin:
            return existing_admin

        admin_in = AdminCreate(email=email, password=password, name=name)
        return self.admin_service.create(db, obj_in=admin_in)
