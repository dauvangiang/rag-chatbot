from typing import Any, List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api import deps
from app.core.exceptions import AuthorizationError, BadRequestError, NotFoundError
from app.models.admin import Admin
from app.schemas.admin import Admin as AdminSchema, AdminCreate, AdminUpdate
from app.schemas.base import BaseResponse
from app.services.admin_service import AdminService

router = APIRouter()
admin_service = AdminService()


@router.get("/list", response_model=BaseResponse[List[AdminSchema]])
def get_admins(
        db: Session = Depends(deps.get_db),
        current_admin: Admin = Depends(deps.get_current_super_admin),
        search: str | None = Query(None),
        active: bool | None = Query(None),
        skip: int = 0,
        limit: int = 20,
) -> Any:
    admins = admin_service.get_admins(db, search=search, active=active, skip=skip, limit=limit)
    count = admin_service.count_admins(db, search=search, active=active)
    return BaseResponse[List[AdminSchema]](data=admins, total=count, skip=skip, limit=limit)


@router.post("/create", response_model=BaseResponse[AdminSchema])
def create_admin(
        *,
        db: Session = Depends(deps.get_db),
        current_admin: Admin = Depends(deps.get_current_super_admin),
        request: AdminCreate,
) -> Any:
    admin = admin_service.get_by_email(db, email=request.email)
    if admin:
        raise BadRequestError(detail="admin_already_exists")

    admin = admin_service.create(db, obj_in=request)
    db.commit()
    return BaseResponse[AdminSchema](data=admin)


# todo: test
@router.get("/me", response_model=BaseResponse[AdminSchema])
def read_admin_me(
        current_admin: Admin = Depends(deps.get_current_admin),
) -> Any:
    """
    Get current admin.
    """
    return BaseResponse[AdminSchema](data=current_admin)


# todo: test
@router.put("/me", response_model=BaseResponse[AdminSchema])
def update_admin_me(
        *,
        db: Session = Depends(deps.get_db),
        admin_in: AdminUpdate,
        current_admin: Admin = Depends(deps.get_current_admin),
) -> Any:
    """
    Update current admin.
    """
    admin = admin_service.update(db, db_obj=current_admin, obj_in=admin_in)
    return BaseResponse[AdminSchema](data=admin)


# todo: test
@router.get("/{admin_id}", response_model=BaseResponse[AdminSchema])
def read_admin_by_id(
        admin_id: int,
        current_admin: Admin = Depends(deps.get_current_admin),
        db: Session = Depends(deps.get_db),
) -> Any:
    """
    Get a specific admin by id.
    """
    admin = admin_service.get(db, id=admin_id)
    if not admin:
        raise NotFoundError(detail="admin_not_found")

    if admin == current_admin:
        return admin
    if not admin_service.is_super_admin(current_admin):
        raise AuthorizationError(detail="admin_not_super_admin")
    return BaseResponse[AdminSchema](data=admin)


# todo: test
@router.put("/{admin_id}", response_model=BaseResponse[AdminSchema])
def update_admin(
        *,
        db: Session = Depends(deps.get_db),
        admin_id: int,
        admin_in: AdminUpdate,
        current_admin: Admin = Depends(deps.get_current_super_admin),
) -> Any:
    """
    Update a admin.
    """
    admin = admin_service.get(db, id=admin_id)
    if not admin:
        raise NotFoundError(detail="admin_not_found")
    admin = admin_service.update(db, db_obj=admin, obj_in=admin_in)
    return BaseResponse[AdminSchema](data=admin)
