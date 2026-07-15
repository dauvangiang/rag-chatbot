from datetime import date
from pydantic import computed_field

from app.schemas.base import BaseSchema
from app.schemas.enums import DocumentType


class MonthlyStats(BaseSchema):
    month: date
    conv_count: int = 0
    user_message_count: int = 0

    @computed_field
    def month_str(self) -> str:
        # Format thành MM/YYYY
        return self.month.strftime("%m/%Y")

class DocumentByType(BaseSchema):
    type: DocumentType
    type_str: str | None = None,
    count: int = 0