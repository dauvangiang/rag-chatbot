from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict

from app.schemas.base import BaseSchema
from app.schemas.enums import DocumentType, DocumentStatus


# Shared properties
class DocumentBase(BaseModel):
    bot_id: Optional[int] = None
    title: str
    source: Optional[str] = None
    type: DocumentType
    description: Optional[str] = None
    status: DocumentStatus = DocumentStatus.PROCESSING


class DocumentCreate(DocumentBase):
    pass


class DocumentUpdate(DocumentBase):
    id: Optional[int] = None
    title: Optional[str] = None
    source: Optional[str] = None
    type: Optional[DocumentType] = None
    status: Optional[DocumentStatus] = None


class DocumentInDB(DocumentBase):
    id: Optional[int] = None
    bot_id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class Document(DocumentInDB):
    pass


class DocumentDeleteRequest(BaseSchema):
    document_ids: List[int]
    # bot_id: int


class DocumentShort(BaseSchema):
    id: int
    title: str
    source: str | None = None
    pages: list[int] | None  = None

    model_config = ConfigDict(from_attributes=True)

class DocumentReprocess(BaseSchema):
    document_id: int