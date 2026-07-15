from datetime import date
from typing import Sequence

from sqlalchemy import select, func, update, or_
from sqlalchemy.orm import Session

from app.models import Message, User
from app.models import Conversation
from app.schemas.conversation import ConversationCreate, ConversationUpdate
from app.schemas.statistic import MonthlyStats
from app.services.base_service import BaseService
import uuid


class ConversationService(BaseService[Conversation, ConversationCreate, ConversationUpdate]):
    def __init__(self):
        super().__init__(Conversation)

    def get_by_uid_and_user_id(self, db: Session, *, uid: uuid.UUID, user_id: int):
        """
        Get a conversation by uid and user_id
        """
        stmt = (
            select(Conversation)
            .where(Conversation.uid == uid, Conversation.user_id == user_id, Conversation.deleted.is_(False))
        )
        return db.scalar(stmt)

    def get_by_uid(self, db: Session, *, uid: uuid.UUID):
        """
        Get a conversation by uid
        """
        stmt = (
            select(Conversation)
            .where(Conversation.uid == uid, Conversation.deleted.is_(False))
        )
        return db.scalar(stmt)

    def count(self, db: Session, *, user_id: int, bot_id: int = None):
        """
        Count conversations of company
        """
        filters = [Conversation.user_id == user_id, Conversation.deleted.is_(False)]
        if bot_id:
            filters.append(Conversation.bot_id == bot_id)
        return db.scalar(select(func.count(Conversation.id)).where(*filters))

    def get_conversations(self, db: Session, *, skip: int = 0, limit: int = 100, user_id: int = None, bot_id: int = None) -> Sequence[Conversation]:
        filters = [Conversation.user_id == user_id, Conversation.deleted.is_(False)]
        if bot_id:
            filters.append(Conversation.bot_id == bot_id)
        stmt = (
            select(Conversation)
            .where(*filters)
            .order_by(Conversation.last_message_at.desc())
            .offset(skip).limit(limit)
        )
        return db.scalars(stmt).all()

    def get_monthly_stats(self, db: Session, *, org_id: int, start_month: date, end_month: date) -> Sequence[MonthlyStats]:
        """
        Hàm đếm số lượng cuộc trò chuyện theo tháng
        """
        filters = [
            User.org_id == org_id,
            Conversation.created_at >= start_month,
            Conversation.created_at < end_month,  # Do khi truyền vào đã truyền ngày đầu của tháng kế tiếp
            Conversation.deleted.is_(False)
        ]
        date_trunc_created = func.date_trunc('month', Conversation.created_at)
        stmt = (
            select(
                date_trunc_created.label("month"),
                func.count(Conversation.id).label("conv_count")
            )
            .join(User, onclause=Conversation.user_id == User.id)
            .where(*filters)
            .group_by(date_trunc_created)
            .order_by(date_trunc_created)
        )
        rows = db.execute(stmt).all()
        return [
            MonthlyStats(month=row.month, conv_count=row.conv_count)
            for row in rows
        ]

    def get_uids_belong_to_user(self, db, *, user_id: int, conversation_uids: list[uuid.UUID] = None) -> list[uuid.UUID]:
        filters = [Conversation.user_id == user_id]
        if conversation_uids:
            filters.append(Conversation.uid.in_(conversation_uids))
        filters.append(Conversation.deleted.is_(False))

        stmt = select(Conversation.uid).where(*filters)

        return db.execute(stmt).scalars().all()

    def soft_delete(self, db: Session, *, user_id: int, uids: list[uuid.UUID]):
        filters = [
            Conversation.user_id == user_id,
            Conversation.uid.in_(uids),
            Conversation.deleted.is_(False)
        ]
        stmt = (
            update(Conversation)
            .where(*filters)
            .values(deleted=True)
        )
        db.execute(stmt)

    def search_conversation(self, db: Session, *, user_id: int, search_keyword: str = None) -> Sequence[Conversation]:
        filters = [Conversation.user_id == user_id]
        if search_keyword and search_keyword.strip():
            search_pattern = f"%{search_keyword}%"
            filters.append(
                or_(
                    Conversation.title.ilike(search_pattern),
                    Message.content.ilike(search_pattern),
                )
            )
        filters.append(Conversation.deleted.is_(False))

        stmt = (
            select(Conversation).distinct()
            .join(Message, onclause=(Conversation.uid == Message.conversation_uid) & (Message.deleted.is_(False)), isouter=True)
            .where(*filters)
        )

        return db.execute(stmt).scalars().all()
