from datetime import datetime
from typing import Optional

from pydantic import ConfigDict

from app.schemas.base import BaseSchema


class OrganizationBase(BaseSchema):
    name: str
    email: str
    phone: Optional[str] = None
    description: Optional[str] = None


class OrganizationCreate(OrganizationBase):
    password: str


class OrganizationUpdate(OrganizationBase):
    id: int
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    password: Optional[str] = None

class OrganizationInDB(OrganizationBase):
    id: int
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)

class Organization(OrganizationInDB):
    pass