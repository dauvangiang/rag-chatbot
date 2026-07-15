from datetime import datetime

from sqlalchemy import ForeignKey, DateTime, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.schemas.enums import MessageStatus, BaseEnum, StageLLM


class LLMLog(Base):
    __tablename__ = 'llm_logs'

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, index=True)
    message_id: Mapped[int] = mapped_column(ForeignKey('messages.id'), index=True)
    model: Mapped[str]
    stage: Mapped[StageLLM | None] = mapped_column(BaseEnum(StageLLM, int))
    raw_response: Mapped[dict | list | None] = mapped_column(JSONB)
    latency_ms: Mapped[int] # thời gian llm phản hồi
    prompt_tokens: Mapped[int | None]
    completion_tokens: Mapped[int | None]
    output_tokens: Mapped[int | None]
    status: Mapped[MessageStatus] = mapped_column(BaseEnum(MessageStatus, int))
    error: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
