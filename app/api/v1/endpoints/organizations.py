from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api import deps
from app.core.exceptions import BadRequestError
from app.models import Admin
from app.schemas.base import BaseResponse
from app.schemas.organization import Organization as OrganizationSchema, OrganizationUpdate, OrganizationCreate
from app.services.organization_service import OrganizationService

router = APIRouter()
org_service = OrganizationService()


@router.post("/create", response_model=BaseResponse[OrganizationSchema])
def create_organization(
        *,
        db: Session = Depends(deps.get_db),
        current_admin: Admin = Depends(deps.get_current_super_admin),
        request: OrganizationCreate,
):
    org = org_service.get_by_email(db, email=request.email)
    if org:
        raise BadRequestError("org_already_exists")

    org = org_service.create(db, obj_in=request)
    db.commit()
    return BaseResponse[OrganizationSchema](data=org)


@router.post("/update", response_model=BaseResponse[OrganizationSchema])
def update_organization(
        *,
        db: Session = Depends(deps.get_db),
        current_admin: Admin = Depends(deps.get_current_super_admin),
        request: OrganizationUpdate,
):
    org = org_service.get_by_id(db, id=request.id)
    if not org:
        raise BadRequestError("org_not_exist")

    org = org_service.update(db, db_obj=org, obj_in=request)
    db.commit()
    return BaseResponse[OrganizationSchema](data=org)


@router.get("/list", response_model=BaseResponse[List[OrganizationSchema]])
def list_organizations(
        *,
        db: Session = Depends(deps.get_db),
        current_admin: Admin = Depends(deps.get_current_super_admin),
        active: bool | None = None,
        search: str | None = None,
        skip: int = 0,
        limit: int = 20
):
    organizations = org_service.get_list(db, active=active, search=search, skip=skip, limit=limit)
    total = org_service.count_organizations(db, active=active, search=search)
    return BaseResponse[List[OrganizationSchema]](data=organizations, total=total, skip=skip, limit=limit)
