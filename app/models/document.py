from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Boolean
from sqlalchemy.sql import func
from app.core.database import Base
from app.schemas.enums import DocumentType, BaseEnum
from sqlalchemy.orm import Mapped, mapped_column

from app.schemas.enums import DocumentStatus


class Document(Base):
    __tablename__ = 'documents'

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, index=True)
    bot_id: Mapped[int] = mapped_column(ForeignKey('bots.id'), index=True)
    title: Mapped[str]
    source: Mapped[str]
    type: Mapped[DocumentType] = mapped_column(BaseEnum(DocumentType, int))
    description: Mapped[str | None]
    status: Mapped[DocumentStatus] = mapped_column(BaseEnum(DocumentStatus, int))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now(), onupdate=func.now())
    deleted: Mapped[bool] = mapped_column(Boolean, default=False)
