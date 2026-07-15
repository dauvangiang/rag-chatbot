from datetime import datetime
from typing import Optional
from pydantic import ConfigDict
import uuid

from app.schemas.base import BaseSchema


class ConversationBase(BaseSchema):
    bot_id: Optional[int]
    user_id: Optional[int]
    title: Optional[str] = None
    last_message_at: Optional[datetime] = None


class ConversationCreate(ConversationBase):
    pass


class ConversationInDB(ConversationBase):
    id: Optional[int] = None
    uid: Optional[uuid.UUID] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class ConversationUpdate(ConversationBase):
    id: Optional[int] = None
    uid: Optional[uuid.UUID] = None
    bot_id: Optional[int] = None
    user_id: Optional[int] = None
    updated_at: Optional[datetime] = None


class Conversation(ConversationInDB):
    pass


class ConversationDelete(BaseSchema):
    uids: list[uuid.UUID]
