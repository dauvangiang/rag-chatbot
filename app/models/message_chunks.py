from datetime import datetime

from sqlalchemy import ForeignKey, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class MessageChunk(Base):
    __tablename__ = 'message_chunks'

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, index=True)
    question_id: Mapped[int | None] = mapped_column(ForeignKey('messages.id'))
    answer_id: Mapped[int | None] = mapped_column(ForeignKey('messages.id'))
    chunk_id: Mapped[int | None] = mapped_column(ForeignKey('chunks.id'))
    score: Mapped[float] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
