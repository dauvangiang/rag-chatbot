from datetime import datetime
from typing import Optional
from pydantic import EmailStr, ConfigDict

from app.schemas.base import BaseSchema


class AdminBase(BaseSchema):
    email: Optional[EmailStr | str] = None
    name: Optional[str] = None
    is_active: Optional[bool] = True
    is_super_admin: bool = False
    required_change_pw: bool = True


class AdminCreate(AdminBase):
    name: str
    email: EmailStr | str
    password: str
    required_change_pw: Optional[bool] = True


class AdminUpdate(AdminBase):
    name: Optional[str] = None
    password: Optional[str] = None
    required_change_pw: Optional[bool] = False


class AdminInDB(AdminBase):
    id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class Admin(AdminInDB):
    pass
