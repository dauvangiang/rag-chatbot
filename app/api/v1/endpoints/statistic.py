from datetime import date

from dateutil.relativedelta import relativedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api import deps
from app.core.exceptions import BadRequestError
from app.models import Organization
from app.schemas.base import BaseResponse
from app.schemas.statistic import MonthlyStats, DocumentByType
from app.services.conversation_service import ConversationService
from app.services.document_service import DocumentService
from app.services.message_service import MessageService

router = APIRouter()
conversation_service = ConversationService()
message_service = MessageService()
document_service = DocumentService()

@router.get("/monthly-stats", response_model=BaseResponse[list[MonthlyStats]])
def get_monthly_conversations_stats(
        db: Session = Depends(deps.get_db),
        current_org: Organization = Depends(deps.get_current_org),
        start_month: date | None = Query(None, alias="startMonth"),
        end_month: date | None = Query(None, alias="endMonth")
):
    """
    Thống kê số cuộc trò chuyện và số truy vấn từ người dùng theo tháng (tối đa 6 tháng)
    """
    if not start_month or not end_month:
        end_month = date.today()
        start_month = end_month - relativedelta(months=6)

    start_month = start_month.replace(day=1)
    end_month = (end_month + relativedelta(months=1)).replace(day=1)

    # Check số tháng tối đa phải <= 6
    month_count = (end_month.year * 12 + end_month.month) - (start_month.year * 12 + start_month.month)
    if month_count < 0 or month_count > 6:
        raise BadRequestError("invalid_time_period")

    conv_stats = conversation_service.get_monthly_stats(db, org_id=current_org.id, start_month=start_month, end_month=end_month)
    user_query_stats = message_service.get_monthly_stats(db, org_id=current_org.id, start_month=start_month, end_month=end_month)
    conv_dict = {item.month: item for item in conv_stats}
    user_query_dict = {item.month: item for item in user_query_stats}

    result = []
    current_month = start_month
    while current_month < end_month:
        record = MonthlyStats(month=current_month)

        conv = conv_dict.get(current_month)
        user_query = user_query_dict.get(current_month)
        if conv:
            record.conv_count = conv.conv_count
        if user_query:
            record.user_message_count = user_query.user_message_count

        result.append(record)
        current_month += relativedelta(months=1)

    return BaseResponse(data=result)


@router.get("/doc-by-type", response_model=BaseResponse[list[DocumentByType]])
def get_document_stats_by_type(
        db: Session = Depends(deps.get_db),
        current_org: Organization = Depends(deps.get_current_org),
        start_date: date | None = Query(None, alias="startDate"),
        end_date: date | None = Query(None, alias="endDate"),
):
    """
    Thống kê số lượng tài liệu theo từng loại
    """
    result = document_service.get_document_stats_by_type(db, org_id=current_org.id, start_date=start_date, end_date=end_date)
    return BaseResponse(data=result)
