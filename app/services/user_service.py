import logging
from typing import Optional, Union, Dict, Any, Sequence

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.core.security import get_password_hash, verify_password
from app.models import User
from app.schemas.user import UserCreate, UserUpdate
from app.services.base_service import BaseService

logger = logging.getLogger(__name__)


class UserService(BaseService[User, UserCreate, UserUpdate]):
    def __init__(self):
        super().__init__(User)

    def get_by_email_and_org_id(self, db: Session, *, email: str, org_id: int | None = None) -> Optional[User]:
        filters = [User.email == email, User.deleted.is_(False)]
        if org_id:
            filters.append(User.org_id == org_id)

        return db.scalar(select(User).where(*filters))

    def get_by_email(self, db: Session, *, email: str) -> Optional[User]:
        return db.scalar(select(User).where(User.email == email, User.deleted.is_(False)))

    # def get_by_api_key(self, db: Session, *, api_key: uuid.UUID) -> Optional[User]:
    #     """
    #     Get a company by api_key
    #     """
    #     return db.query(User).filter(User.api_key == api_key).first()

    def create(self, db: Session, *, obj_in: UserCreate, refresh: bool = True) -> User:
        obj_in.password = get_password_hash(obj_in.password)
        return super().create(db, obj_in=obj_in, refresh=refresh)

    def update(self, db: Session, *, db_obj: User, obj_in: Union[UserUpdate, Dict[str, Any]], refresh: bool = True) -> User:
        """
        Update a user, hashing the password if it's provided
        """
        if isinstance(obj_in, dict):
            update_data = obj_in
        else:
            update_data = obj_in.model_dump(exclude_unset=True)

        if "password" in update_data and update_data["password"]:
            update_data["password"] = get_password_hash(update_data["password"])

        return super().update(db, db_obj=db_obj, obj_in=update_data, refresh=refresh)

    def authenticate(self, db: Session, *, email: str, password: str) -> Optional[User]:
        """
        Authenticate a user by email and password
        """
        user = self.get_by_email(db, email=email)
        if not user or not verify_password(password, str(user.password)):
            return None
        return user

    def count(self, db: Session, org_id: int | None = None) -> int:
        """
        Count users
        """
        filters = [User.deleted.is_(False)]
        if org_id:
            filters.append(User.org_id == org_id)
        return db.scalar(select(func.count(User.id)).where(*filters))

    def get_users(self, db: Session, *, org_id: int | None = None, skip: int = 0, limit: int = 100) -> Sequence[User]:
        """
        Get multiple users
        """
        filters = [User.deleted.is_(False)]
        if org_id:
            filters.append(User.org_id == org_id)
        return db.scalars(
            select(User)
            .where(*filters)
            .order_by(User.id.desc())
            .offset(skip)
            .limit(limit)
        ).all()

    def get_by_id(self, db, id, org_id):
        filters = [
            User.id == id,
            User.org_id == org_id,
            User.deleted.is_(False),
        ]
        return db.scalar(select(User).where(*filters))
