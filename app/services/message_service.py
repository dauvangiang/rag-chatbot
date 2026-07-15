from datetime import date
from typing import Optional, List, Sequence
from sqlalchemy.orm import Session, load_only
from sqlalchemy import select, func, update, or_

from app.models import Conversation, User, Document, Chunk, MessageChunk
from app.schemas.enums import SenderType
from app.models import Message
from app.schemas.message import MessageCreate, MessageUpdate
from app.schemas.statistic import MonthlyStats
from app.services.base_service import BaseService
import uuid


class MessageService(BaseService[Message, MessageCreate, MessageUpdate]):
    def __init__(self):
        super().__init__(Message)

    def get_chat_history(
            self,
            db: Session,
            *,
            conversation_uid: uuid.UUID,
            limit: Optional[int] = None,
            latest: bool = False,
    ) -> Sequence[Message]:
        """
        Lấy lịch sử chat trong 1 conversation
        - limit: số lượng tin nhắn cần lấy (nếu có)
        - latest: nếu True -> sắp xếp từ mới → cũ, sau đó đảo ngược lại để giữ thứ tự đọc tự nhiên
        """
        stmt = (
            select(Message)
            .where(Message.conversation_uid == conversation_uid, Message.deleted.is_(False))
            .order_by(Message.id.desc() if latest else Message.id.asc())
        )
        if limit is not None:
            stmt = stmt.limit(limit)

        return db.scalars(stmt).all()

    def create_many(self, db: Session, *, items: List[MessageCreate], refresh: bool = False) -> List[Message]:
        """
        Tạo nhiều message trong 1 transaction
        """
        objs = [Message(**item.model_dump()) for item in items]
        db.add_all(objs)
        try:
            db.flush()
            if refresh:
                for obj in objs:
                    db.refresh(obj)
        except Exception:
            db.rollback()
            raise
        return objs

    def get_messages(
            self,
            db: Session,
            *,
            conversation_uid: uuid.UUID,
            skip: int = 0,
            limit: int = 100,
    ):
        """
        Lấy danh sách messages theo conversation với phân trang
        """
        filters = [
            Message.conversation_uid == conversation_uid,
            Message.deleted.is_(False),
        ]
        stmt = (
            select(
                Message,
                Document,
                Chunk.pages
            )
            .select_from(Message)
            .join(
                MessageChunk,
                (MessageChunk.answer_id == Message.id) & (MessageChunk.score > 0),
                isouter=True
            )
            .join(
                Chunk,
                (Chunk.id == MessageChunk.chunk_id) & (Chunk.deleted.is_(False)),
                isouter=True
            )
            .join(
                Document,
                (Document.id == Chunk.document_id) & (Document.deleted.is_(False)),
                isouter=True
            )
            .where(*filters)
            .order_by(Message.id.asc())
            .offset(skip)
            .limit(limit)
        )
        return db.execute(stmt).all()

    def get_messages_v2(
            self,
            db: Session,
            *,
            conversation_uid: uuid.UUID
    ) -> Sequence[Message]:
        """
        Lấy danh sách messages theo conversation
        """
        stmt = (
            select(Message)
            .options(load_only(Message.id, Message.sender, Message.content))
            .where(Message.conversation_uid == conversation_uid, Message.deleted.is_(False))
            .order_by(Message.updated_at.asc(), Message.id.asc())
        )
        return db.scalars(stmt).all()

    def get_messages_v3(
            self,
            db: Session,
            *,
            conversation_uid: uuid.UUID
    ):
        """
        Lấy danh sách messages theo conversation
        """
        stmt = (
            select(Message)
            .options(load_only(Message.id, Message.sender, Message.content))
            .where(Message.conversation_uid == conversation_uid, Message.deleted.is_(False))
            .order_by(Message.updated_at.asc(), Message.id.asc())
        )
        rows = db.scalars(stmt).all()
        return [
            {
                "sender": row.sender,
                "content": row.content
            }
            for row in rows
        ]

    def get_monthly_stats(self, db: Session, *, org_id: int, start_month: date, end_month: date) -> list[MonthlyStats]:
        """
        Hàm đếm số lượng tin nhắn từ người dùng theo tháng
        """
        filters = [
            User.org_id == org_id,
            Message.sender == SenderType.USER,
            Message.created_at >= start_month,
            Message.created_at < end_month,  # Do khi truyền vào đã truyền ngày đầu của tháng kế tiếp
            Message.deleted.is_(False),
            Conversation.deleted.is_(False)
        ]
        date_trunc_created = func.date_trunc("month", Message.created_at)
        stmt = (
            select(
                date_trunc_created.label("month"),
                func.count(Message.id).label("count")
            )
            .join(Conversation, Message.conversation_uid == Conversation.uid)
            .join(User, User.id == Conversation.user_id)
            .where(*filters)
            .group_by(date_trunc_created)
            .order_by(date_trunc_created)
        )
        rows = db.execute(stmt).all()
        return [
            MonthlyStats(month=row.month, user_message_count=row.count)
            for row in rows
        ]

    def soft_delete_by_conversations(self, db: Session, conversation_uids: list[uuid.UUID]):
        filters = [
            Message.conversation_uid.in_(conversation_uids),
            Message.deleted.is_(False)
        ]
        stmt = (
            update(Message)
            .where(*filters)
            .values(deleted=True)
        )
        db.execute(stmt)