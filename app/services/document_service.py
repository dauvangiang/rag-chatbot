from datetime import date
from typing import List, Sequence

from sqlalchemy import or_, select, func
from sqlalchemy.orm import Session
from app.models import Bot
from app.schemas.enums import DocumentType
from app.schemas.statistic import DocumentByType
from app.schemas.enums import DocumentStatus
from app.services.base_service import BaseService
from app.schemas.document import DocumentCreate, DocumentUpdate, DocumentShort
from app.models import Document


class DocumentService(BaseService[Document, DocumentCreate, DocumentUpdate]):
    def __init__(self):
        super().__init__(Document)

    def get_documents_belong_to_bot(self, db: Session, *, bot_id: int) -> List[DocumentShort]:
        stmt = (
            select(Document.id, Document.title, Document.source)
            .where(Document.bot_id == bot_id, Document.deleted.is_(False))
        )

        results = db.execute(stmt).all()
        return [
            DocumentShort(id=row.id, title=row.title, source=row.source)
            for row in results
        ]

    def delete(self, db, *, ids):
        filters = [
            Document.id.in_(ids),
            Document.deleted.is_(False)
        ]
        self.soft_delete(db, filters=filters)

    def get_invalid_document_ids_for_org(self, db: Session, *, document_ids: List[int], org_id: int):
        """
        Get document IDs that are NOT present in the database for the given user
        """
        existing_ids = db.scalars(
            select(Document.id)
            .where(Document.id.in_(document_ids), Document.org_id == org_id, Document.deleted.is_(False))
        ).all()

        # Chuyển list[Row] -> set[int]
        existing_ids_set = set(doc_id for (doc_id,) in existing_ids)

        # Trả về các document_ids không tồn tại trong DB
        invalid_ids = [doc_id for doc_id in document_ids if doc_id not in existing_ids_set]
        return invalid_ids

    def count(
            self,
            db: Session,
            *,
            bot_id: int,
            type: DocumentType,
            status: DocumentStatus,
            search: str
    ) -> int:
        """
        Count document of Company
        """
        filters = [Document.deleted.is_(False)]
        if bot_id is not None:
            filters.append(Document.bot_id == bot_id)
        if type is not None:
            filters.append(Document.type == type)
        if status is not None:
            filters.append(Document.status == status)
        if search and search.strip():
            search_pattern = f"%{search}%"
            filters.append(
                or_(
                    Document.title.ilike(search_pattern),
                    Document.source.ilike(search_pattern),
                    Document.description.ilike(search_pattern),
                )
            )

        return db.scalar(select(func.count(Document.id)).where(*filters))

    def get_documents(
            self,
            db: Session,
            *,
            bot_id: int,
            skip: int,
            limit: int,
            type: DocumentType,
            status: DocumentStatus,
            search: str
    ) -> Sequence[Document]:
        """
        Get multiple records
        """
        filters = [Document.deleted == False]
        if bot_id is not None:
            filters.append(Document.bot_id == bot_id)
        if type is not None:
            filters.append(Document.type == type)
        if status is not None:
            filters.append(Document.status == status)
        if search and search.strip():
            search_pattern = f"%{search}%"
            filters.append(
                or_(
                    Document.title.ilike(search_pattern),
                    Document.source.ilike(search_pattern),
                    Document.description.ilike(search_pattern),
                )
            )

        return db.scalars(
            select(Document)
            .where(*filters)
            .offset(skip)
            .limit(limit)
            .order_by(Document.id.desc())
        ).all()

    def get_existing_document_ids(self, db: Session, document_ids: List[int], org_id: int) -> List[int]:
        results = db.scalars(
            select(Document.id)
            .where(Document.id.in_(document_ids), Document.org_id == org_id, Document.deleted.is_(False))
        ).all()
        return [doc_id for doc_id in results]

    def get_unprocessed_documents(self, db: Session, bot_id: int, document_ids: List[int]) -> Sequence[Document]:
        return db.scalars(
            select(Document)
            .where(
                Document.id.in_(document_ids),
                Document.bot_id == bot_id,
                Document.status != DocumentStatus.PROCESSING,
                Document.deleted.is_(False)
            )
        ).all()

    def get_document_by_id(self, db: Session, *, document_id: int, org_id: int | None = None) -> Document:
        filters = [Document.id == document_id, Document.deleted.is_(False)]
        if org_id:
            filters.append(Bot.org_id == org_id)

        return db.scalar(
            select(Document)
            .join(Bot, onclause=Bot.id == Document.bot_id)
            .filter(*filters)
        )

    def get_document_by_id_and_bot_id(self, db: Session, *, document_id: int, bot_id: int) -> Document:
        filters = [Document.id == document_id, Document.bot_id == bot_id, Document.deleted.is_(False)]
        return db.scalar(select(Document).filter(*filters))

    def get_document_stats_by_type(self, db: Session, *, org_id: int, start_date: date = None, end_date: date = None) -> List[DocumentByType]:
        """
        Thống kê số lượng tài liệu theo loại
        """
        filters = [Bot.org_id == org_id, Bot.deleted.is_(False), Document.deleted.is_(False)]
        if start_date and end_date:
            filters.append(Document.created_at >= start_date)
            filters.append(Document.created_at <= end_date)

        stmt = (
            select(
                Document.type,
                func.count(Document.id).label("count")
            )
            .select_from(Document)
            .join(Bot, Bot.id == Document.bot_id)
            .where(*filters)
            .group_by(Document.type)
            .order_by(Document.type.asc())
        )

        rows = db.execute(stmt).all()
        return [
            DocumentByType(type=row.type, type_str=row.type.name, count=row.count)
            for row in rows
        ]

    def count_unassigned_documents(self, db, *, org_id, type, search, document_ids_assigned):
        filters = [Document.org_id == org_id, Document.id.notin_(document_ids_assigned), Document.deleted.is_(False)]
        if type is not None:
            filters.append(Document.type == type)
        if search and search.strip():
            search_pattern = f"%{search}%"
            filters.append(
                or_(
                    Document.title.ilike(search_pattern),
                    Document.source.ilike(search_pattern),
                    Document.description.ilike(search_pattern),
                )
            )

        return db.scalar(select(func.count(Document.id)).where(*filters))

    def get_unassigned_documents(self, db, org_id, skip, limit, type, search, document_ids_assigned):
        filters = [Document.org_id == org_id, Document.id.notin_(document_ids_assigned), Document.deleted.is_(False)]
        if type is not None:
            filters.append(Document.type == type)
        if search and search.strip():
            search_pattern = f"%{search}%"
            filters.append(
                or_(
                    Document.title.ilike(search_pattern),
                    Document.source.ilike(search_pattern),
                    Document.description.ilike(search_pattern),
                )
            )

        return db.scalars(
            select(Document)
            .where(*filters)
            .offset(skip)
            .limit(limit)
        ).all()


    def get_document_id(self, db: Session, *, id: int, bot_id: int):
        return db.scalar(select(Document.id).where(Document.id == id, Document.bot_id == bot_id, Document.deleted.is_(False)))

    def count_document_success(self, db, bot_id):
        return db.scalar(select(func.count(Document.id)).where(Document.bot_id == bot_id, Document.deleted.is_(False)))

    def delete_by_bot_ids(self, db, bot_ids):
        filters = [
            Document.bot_id.in_(bot_ids),
            Document.deleted.is_(False)
        ]
        self.soft_delete(db, filters=filters)

    def get_by_bot_ids(self, db, bot_ids):
        filters = [Document.bot_id.in_(bot_ids), Document.deleted.is_(False)]
        return db.scalars(select(Document).where(*filters)).all()
