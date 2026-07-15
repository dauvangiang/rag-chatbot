from datetime import datetime

from sqlalchemy import DateTime, ForeignKey
from sqlalchemy.sql import func
from app.core.database import Base
from sqlalchemy.orm import Mapped, mapped_column

from app.schemas.enums import BaseEnum, ModelType


class Bot(Base):
    __tablename__ = 'bots'

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, index=True)
    org_id: Mapped[int] = mapped_column(ForeignKey('organizations.id'), index=True)
    name: Mapped[str]
    model: Mapped[ModelType] = mapped_column(BaseEnum(ModelType, str))
    instruction: Mapped[str]
    is_active: Mapped[bool] = mapped_column(default=False)
    description: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now(), onupdate=func.now())
    deleted: Mapped[bool] = mapped_column(default=False)
