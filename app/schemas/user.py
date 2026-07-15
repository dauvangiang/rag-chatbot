from datetime import datetime
from typing import Optional
from pydantic import EmailStr, ConfigDict

from app.schemas.base import BaseSchema


class UserBase(BaseSchema):
    name: str
    email: Optional[EmailStr | str] = None
    phone: Optional[str] = None


class UserCreate(UserBase):
    name: Optional[str] = None
    email: EmailStr | str
    password: str
    org_id: Optional[int] = None


# Properties to receive via API on update
class UserUpdate(BaseSchema):
    phone: Optional[str] = None
    password: Optional[str] = None
    old_password: Optional[str] = None
    is_active: Optional[bool] = True


class UserInDB(UserBase):
    id: Optional[int] = None
    org_id: Optional[int] = None
    is_active: Optional[bool] = True
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# Additional properties to return via API
class User(UserInDB):
    pass
