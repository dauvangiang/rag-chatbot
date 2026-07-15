from typing import Any, List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api import deps
from app.core.exceptions import BadRequestError, NotFoundError
from app.schemas.base import BaseResponse, IdsRequest
from app.core.security import verify_password
from app.models import Admin, Organization
from app.models import User
from app.services import AdminService
from app.services.auth_service import AuthService
from app.services.user_service import UserService
from app.schemas.user import UserCreate, User as UserSchema, UserUpdate

router = APIRouter()
auth_service = AuthService()
user_service = UserService()
admin_service = AdminService()


@router.post("/create", response_model=BaseResponse[UserSchema])
def create_user(
        *,
        db: Session = Depends(deps.get_db),
        current_org: Organization = Depends(deps.get_current_org),
        request: UserCreate,
) -> Any:
    user = user_service.get_by_email_and_org_id(db, email=request.email, org_id=request.org_id)
    if user:
        raise BadRequestError("user_already_exists")

    request.org_id = current_org.id
    user = user_service.create(db, obj_in=request)
    db.commit()
    return BaseResponse[UserSchema](data=user)


@router.get("/list", response_model=BaseResponse[List[UserSchema]])
def get_users(
        db: Session = Depends(deps.get_db),
        current_org: Organization = Depends(deps.get_current_org),
        skip: int = 0,
        limit: int = 100,
) -> Any:
    """
     Get list users
     """
    total = user_service.count(db, org_id=current_org.id)
    users = user_service.get_users(db, org_id=current_org.id, skip=skip, limit=limit)
    return BaseResponse(
        total=total,
        skip=skip,
        limit=limit,
        data=users
    )


@router.get("/me", response_model=BaseResponse[UserSchema])
def get_me(
        current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Get current user.
    """
    return BaseResponse[UserSchema](data=current_user)


# todo
@router.put("/update/me", response_model=BaseResponse[UserSchema])
def update_me(
        *,
        db: Session = Depends(deps.get_db),
        user_in: UserUpdate,
        current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Update current user.
    """
    # Nếu người dùng muốn đổi mật khẩu thì phải cung cấp old_password đúng
    if user_in.password is not None and user_in.password.strip() != "":
        if not user_in.old_password:
            raise BadRequestError("old_password_required")
        if not verify_password(user_in.old_password, current_user.password):
            raise BadRequestError("old_password_incorrect")
    else:
        user_in_dict = user_in.model_dump(exclude_unset=True, exclude={"old_password", "password"})

    user = user_service.update(db, db_obj=current_user, obj_in=user_in_dict)
    db.commit()
    return BaseResponse[UserSchema](data=user)


@router.post("/delete", response_model=BaseResponse)
def delete_users(
        *,
        db: Session = Depends(deps.get_db),
        current_org = Depends(deps.get_current_org),
        request = IdsRequest
):
    user = user_service.get_by_id(db, id=request.ids[0], org_id=request.org_id)
    if not user:
        raise NotFoundError("user_not_exist")

