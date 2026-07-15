import uuid
from typing import Optional

from app.schemas.base import BaseSchema


class ChatRequest(BaseSchema):
    bot_id: int
    question: str
    conversation_uid: Optional[uuid.UUID] = None
