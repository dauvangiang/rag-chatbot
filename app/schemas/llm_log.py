from typing import Optional

from app.schemas.base import BaseSchema
from app.schemas.enums import MessageStatus
from app.schemas.enums import StageLLM


class LLMLogBase(BaseSchema):
    message_id: int
    model: str
    stage: Optional[StageLLM] = None
    raw_response: str
    latency_ms: int
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    status: MessageStatus
    error: Optional[str] = None


class LLMLogCreate(LLMLogBase):
    pass

class LLMLogUpdate(LLMLogBase):
    pass