import logging
import uuid
from typing import Generator
from fastapi import Depends, HTTPException, status, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.redis_client import get_redis
from app.core.security import verify_token
from app.models import User
from app.models import Admin
from app.core.exceptions import AuthenticationError
from app.models import Organization
from app.services.admin_service import AdminService
from app.services.organization_service import OrganizationService
from app.services.user_service import UserService

security = HTTPBearer()
admin_service = AdminService()
user_service = UserService()
org_service = OrganizationService()


def get_current_admin(
        db: Session = Depends(get_db),
        credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Admin:
    token = credentials.credentials
    payload = verify_token(token, "admin")
    if payload is None:
        raise AuthenticationError("Could not validate credentials")

    try:
        admin_id = int(payload.get("sub"))
    except (TypeError, ValueError):
        raise AuthenticationError("Invalid token payload")

    admin = admin_service.get(db, id=admin_id)
    if admin is None:
        raise AuthenticationError("Admin not found")

    if not admin_service.is_active(admin):
        raise AuthenticationError("Inactive admin")

    return admin


def get_current_super_admin(
        current_admin: Admin = Depends(get_current_admin),
) -> Admin:
    if not admin_service.is_super_admin(current_admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The admin doesn't have enough privileges"
        )
    return current_admin


def get_current_user(
        db: Session = Depends(get_db),
        authorization: str = Header(None),
        x_api_key: uuid.UUID = Header(None, alias="x-api-key")
) -> User:
    user = None

    # Ưu tiên Bear token nếu có:
    if authorization and authorization.startswith("Bearer "):
        token = authorization[7:]
        payload = verify_token(token, "user")
        if not payload:
            raise AuthenticationError("Could not validate credentials")
        user = user_service.get(db, id=payload.get("sub"))
        if user is None:
            raise AuthenticationError("User not found")

    # elif x_api_key:
    #     user = user_service.get_by_api_key(db, api_key=x_api_key)
    if not user:
        raise AuthenticationError("Could not validate credentials")

    return user

def get_current_org(
        db: Session = Depends(get_db),
        authorization: str = Header(None),
) -> Organization:
    org = None

    # Ưu tiên Bear token nếu có:
    if authorization and authorization.startswith("Bearer "):
        token = authorization[7:]
        payload = verify_token(token, "organization")
        if not payload:
            raise AuthenticationError("Could not validate credentials")
        org = org_service.get(db, id=payload.get("sub"))
        if org is None:
            raise AuthenticationError("Organization not found")

    if not org:
        raise AuthenticationError("Could not validate credentials")

    return org