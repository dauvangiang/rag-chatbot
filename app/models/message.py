from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, ARRAY, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.core.database import Base
from app.schemas.enums import SenderType, BaseEnum, MessageStatus
import uuid
from sqlalchemy.orm import Mapped, mapped_column


class Message(Base):
    __tablename__ = 'messages'

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, index=True)
    conversation_uid: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey('conversations.uid'))
    sender: Mapped[SenderType] = mapped_column(BaseEnum(SenderType, str))
    content: Mapped[str | None]
    media_refs: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    status: Mapped[MessageStatus] = mapped_column(BaseEnum(MessageStatus, int))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now(), onupdate=func.now())
    deleted: Mapped[bool] = mapped_column(default=False)
