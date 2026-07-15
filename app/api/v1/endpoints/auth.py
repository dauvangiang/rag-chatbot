from typing import Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api import deps
from app.core.exceptions import AuthenticationError, BadRequestError
from app.models.admin import Admin
from app.schemas.admin import AdminCreate, Admin as AdminSchema
from app.schemas.base import BaseResponse
from app.schemas.token import Token
from app.schemas.auth import AdminLogin, UserLogin, OrgLogin
from app.services.auth_service import AuthService
from app.services.admin_service import AdminService
from app.services.user_service import UserService
from app.services.notification_service import NotificationService

router = APIRouter()
auth_service = AuthService()
admin_service = AdminService()
user_service = UserService()
notification_service = NotificationService()


@router.post("/admin/login", response_model=BaseResponse[Token])
def admin_login(request: AdminLogin, db: Session = Depends(deps.get_db)) -> Any:
    admin = auth_service.authenticate_admin(
        db, email=request.email, password=request.password
    )
    token = Token(
        access_token=auth_service.create_access_token(admin.id, "admin"),
        token_type="bearer"
    )

    return BaseResponse[Token](data=token, message="login_successful")


@router.post("/user/login", response_model=BaseResponse[Token])
def login(request: UserLogin, db: Session = Depends(deps.get_db)) -> Any:
    user = auth_service.authenticate(
        db, email=request.email, password=request.password
    )
    if not user:
        raise AuthenticationError("login_failed")

    token = Token(
        access_token=auth_service.create_access_token(user.id, "user"),
        token_type="bearer"
    )

    return BaseResponse[Token](data=token, message="login_successful")


@router.post("/org/login", response_model=BaseResponse[Token])
def org_login(request: OrgLogin, db: Session = Depends(deps.get_db)) -> Any:
    org = auth_service.authenticate_org(
        db, email=request.email, password=request.password
    )
    if not org:
        raise AuthenticationError("login_failed")

    token = Token(
        access_token=auth_service.create_access_token(org.id, "organization"),
        token_type="bearer"
    )

    return BaseResponse[Token](data=token, message="login_successful")


@router.post("/admin/register", response_model=BaseResponse[AdminSchema])
def register(
        *,
        db: Session = Depends(deps.get_db),
        admin_in: AdminCreate,
        current_admin: Admin = Depends(deps.get_current_admin)
) -> Any:
    """
    Create new admin.
    """
    # Check if admin exists
    admin = admin_service.get_by_email(db, email=admin_in.email)
    if admin:
        raise BadRequestError("admin_already_exists")

    # Create admin
    admin = admin_service.create(db, obj_in=admin_in)

    # Send welcome notification
    notification_service.send_welcome_notification(admin)

    return BaseResponse[AdminSchema](data=admin, message="register_successful")


@router.post("/reset-password", response_model=BaseResponse[Any])
def reset_password(
        *,
        db: Session = Depends(deps.get_db),
        email: str
) -> Any:
    """
    Reset password for admin.
    """
    admin = admin_service.get_by_email(db, email=email)
    if not admin:
        raise BadRequestError("admin_not_found")

    # Send password reset email
    notification_service.send_password_reset_notification(admin, reset_token="")  # TODO: create reset token

    return BaseResponse(message="reset_password_successful")
