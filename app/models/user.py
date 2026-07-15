from datetime import datetime

from sqlalchemy import DateTime, Boolean, ForeignKey
from sqlalchemy.sql import func
from app.core.database import Base
from sqlalchemy.orm import Mapped, mapped_column


class User(Base):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, index=True)
    org_id: Mapped[int | None] = mapped_column(ForeignKey('organizations.id'), index=True)
    name: Mapped[str | None]
    email: Mapped[str] = mapped_column(unique=True, index=True)
    phone: Mapped[str | None]
    password: Mapped[str]
    required_change_pw: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now(), onupdate=func.now())
    deleted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
