from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
import uuid

from app.schemas.base import BaseSchema
from app.schemas.document import DocumentShort
from app.schemas.enums import SenderType, MessageStatus


class MessageBase(BaseSchema):
    conversation_uid: uuid.UUID
    sender: SenderType
    content: str = None
    media_refs: Optional[list[str]] = None
    status: MessageStatus = None


class MessageCreate(MessageBase):
    content: str
    media_refs: Optional[list[str]] = None
    status: MessageStatus


class MessageInDB(MessageBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MessageUpdate(MessageBase):
    pass


class Message(MessageInDB):
    citations: list[DocumentShort | dict] | None = None
