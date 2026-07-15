import uuid
from datetime import datetime
from typing import Optional, List

from pydantic import ConfigDict

from app.schemas.base import BaseSchema
from app.schemas.document import DocumentShort
from app.schemas.enums import ModelType, BotStatus, BotLanguage


# Shared properties
class BotBase(BaseSchema):
    org_id: int | None = None
    name: str
    model: ModelType | None = None
    is_active: Optional[bool] = True
    description: Optional[str] = None


class BotCreate(BotBase):
    instruction: str | None = None

class BotTraining(BaseSchema):
    id: int
    bot_doc_ids: List[int]


class BotUpdate(BaseSchema):
    id: int
    org_id: int | None = None
    name: str | None = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class BotInDB(BotBase):
    id: int
    org_id: int
    created_at: datetime
    updated_at: datetime

    # Cho phép mapping từ đối tượng ORM
    model_config = ConfigDict(from_attributes=True)


class BotWithDocumentCount(BotInDB):
    document_count: int = 0
    document_success: int = 0


class Bot(BotInDB):
    documents: List[DocumentShort] = []


class BotChatRequest(BaseSchema):
    bot_id: int
    question: str
    conversation_uid: Optional[uuid.UUID] = None


class BotChatResponse(BaseSchema):
    bot_id: int
    answer: dict
    conversation_uid: Optional[uuid.UUID] = None
    conversation_title: Optional[str] = None


class BotDeleteRequest(BaseSchema):
    bot_ids: List[int]
