from typing import Optional

from app.schemas.base import BaseSchema


class MessageChunkBase(BaseSchema):
    question_id: Optional[int] = None
    answer_id: Optional[int] = None
    chunk_id: Optional[int] = None
    score: Optional[float] = None


class MessageChunkCreate(MessageChunkBase):
    pass


class MessageChunkUpdate(MessageChunkBase):
    pass
