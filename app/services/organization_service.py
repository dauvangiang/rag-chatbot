from typing import Optional

from sqlalchemy import select, or_, func
from sqlalchemy.orm import Session

from app.core.security import verify_password, get_password_hash
from app.models import Organization
from app.schemas.organization import OrganizationCreate, OrganizationUpdate
from app.services.base_service import BaseService


class OrganizationService(BaseService[Organization, OrganizationCreate, OrganizationUpdate]):
    def __init__(self):
        super().__init__(Organization)

    def create(self, db: Session, *, obj_in: OrganizationCreate, refresh: bool = True) -> Organization:
        obj_in.password = get_password_hash(obj_in.password)
        return super().create(db=db, obj_in=obj_in, refresh=refresh)

    def update(self, db: Session, *, db_obj: Organization, obj_in: OrganizationUpdate, refresh: bool = True) -> Organization:
        if obj_in.password:
            obj_in.password = get_password_hash(obj_in.password)
        return super().update(db=db, db_obj=db_obj, obj_in=obj_in, refresh=refresh)

    def get_by_email(self, db: Session, email: str) -> Optional[Organization]:
        return db.scalar(select(Organization).where(Organization.email == email, Organization.deleted.is_(False)))

    def authenticate(self, db: Session, *, email: str, password: str) -> Optional[Organization]:
        org = self.get_by_email(db, email=email)
        if not org or not verify_password(password, str(org.password)):
            return None
        return org

    def get_list(self, db, active, search, skip, limit):
        filters = []
        if active is not None:
            filters.append(Organization.is_active == active)
        if search and search.strip():
            search_pattern = f"%{search}%"
            filters.append(
                or_(
                    Organization.name.ilike(search_pattern),
                    Organization.email.ilike(search_pattern),
                    Organization.phone.ilike(search_pattern),
                    Organization.address.ilike(search_pattern),
                    Organization.description.ilike(search_pattern),
                )
            )
        filters.append(Organization.deleted.is_(False))

        stmt = (
            select(Organization)
            .where(*filters)
            .order_by(Organization.id.desc())
            .offset(skip)
            .limit(limit)
        )

        return db.execute(stmt).scalars().all()

    def count_organizations(self, db, active, search):
        filters = []
        if active is not None:
            filters.append(Organization.is_active == active)
        if search and search.strip():
            search_pattern = f"%{search}%"
            filters.append(
                or_(
                    Organization.name.ilike(search_pattern),
                    Organization.email.ilike(search_pattern),
                    Organization.phone.ilike(search_pattern),
                    Organization.address.ilike(search_pattern),
                    Organization.description.ilike(search_pattern),
                )
            )
        filters.append(Organization.deleted.is_(False))

        stmt = select(func.count(Organization.id)).where(*filters)
        return db.execute(stmt).scalar()

    def get_by_id(self, db, id):
        filters = [Organization.id == id, Organization.deleted.is_(False)]
        return db.scalar(select(Organization).where(*filters))
