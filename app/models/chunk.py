from datetime import datetime

from sqlalchemy import ForeignKey, DateTime, func, ARRAY, String, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Chunk(Base):
    __tablename__ = 'chunks'

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, index=True)
    point_id: Mapped[str | None] = mapped_column(unique=True, index=True)
    document_id: Mapped[int] = mapped_column(ForeignKey('documents.id'), index=True)
    content: Mapped[str | None]
    pages: Mapped[list[int] | None] = mapped_column(ARRAY(Integer))
    media_refs: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now(), onupdate=func.now())
    deleted: Mapped[bool] = mapped_column(default=False)