from datetime import datetime

from pydantic import ConfigDict

from app.schemas.base import BaseSchema


class ChunkBase(BaseSchema):
    point_id: str | None = None
    document_id: int | None = None
    content: str | None = None
    pages: list[int] | None = None
    media_refs: list[str] | None = None


class ChunkCreate(ChunkBase):
    pass


class ChunkUpdate(ChunkBase):
    id: int
    content: str
    media_refs: list[str] | None = None


class ChunkInDB(ChunkBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChunkDetail(ChunkInDB):
    bot_id: int
    bot_name: str
    document_id: int
    document_title: str

