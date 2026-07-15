from app.models import LLMLog
from app.schemas.llm_log import LLMLogCreate, LLMLogUpdate
from app.services.base_service import BaseService


class LLMLogService(BaseService[LLMLog, LLMLogCreate, LLMLogUpdate]):
    def __init__(self):
        super().__init__(LLMLog)