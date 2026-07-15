from sqlalchemy import select, or_, func
from sqlalchemy.orm import Session

from app.models import Chunk, Bot, Document
from app.schemas.chunk import ChunkCreate
from app.schemas.chunk import ChunkUpdate, ChunkDetail
from app.services.base_service import BaseService


class ChunkService(BaseService[Chunk, ChunkCreate, ChunkUpdate]):
    def __init__(self):
        super().__init__(Chunk)

    def get_chunks_by_point_ids(self, db, point_ids):
        filters = [
            Chunk.point_id.in_(point_ids),
            Chunk.deleted.is_(False)
        ]

        stmt = (
            select(Chunk, Document.title)
            .join(Document, (Chunk.document_id == Document.id) & (Document.deleted.is_(False)))
            .where(*filters)
        )

        return db.execute(stmt).all()

    def get_chunks(self, db, *, bot_id, document_id, search, start_date, end_date, skip, limit):
        filters = []
        if bot_id is not None:
            filters.append(Document.bot_id == bot_id)
        if document_id is not None:
            filters.append(Document.id == document_id)
        if start_date and end_date:
            filters.append(Chunk.updated_at >= start_date)
            filters.append(Chunk.updated_at <= end_date)
        if search and search.strip():
            search_pattern = f"%{search.strip()}%"
            filters.append(
                or_(
                    Chunk.content.ilike(search_pattern),
                )
            )
        filters.append(Chunk.deleted.is_(False))
        filters.append(Document.deleted.is_(False))
        filters.append(Bot.deleted.is_(False))

        stmt = (
            select(
                Chunk.id, Chunk.created_at, Chunk.updated_at, Chunk.content, Chunk.pages, Chunk.media_refs,
                Bot.id.label("bot_id"), Bot.name.label("bot_name"),
                Document.id.label("document_id"), Document.title.label("document_title"),
            )
            .select_from(Chunk)
            .join(Document, Chunk.document_id == Document.id)
            .join(Bot, Document.bot_id == Bot.id)
            .where(*filters)
            .order_by(Chunk.id.desc())
            .offset(skip)
            .limit(limit)
        )

        rows = db.execute(stmt).all()
        return [
            ChunkDetail(
                id=row.id, bot_id=row.bot_id, bot_name=row.bot_name, document_id=row.document_id, document_title=row.document_title,
                content=row.content, pages=row.pages, media_refs=row.media_refs, created_at=row.created_at, updated_at=row.updated_at,
                point_id=None
            ) for row in rows
        ]

    def count(self, db, *, bot_id, document_id, search, start_date, end_date):
        filters = []
        if bot_id is not None:
            filters.append(Document.bot_id == bot_id)
        if document_id is not None:
            filters.append(Document.id == document_id)
        if start_date and end_date:
            filters.append(Chunk.updated_at >= start_date)
            filters.append(Chunk.updated_at <= end_date)
        if search and search.strip():
            search_pattern = f"%{search.strip()}%"
            filters.append(
                or_(
                    Chunk.content.ilike(search_pattern),
                )
            )
        filters.append(Chunk.deleted.is_(False))
        filters.append(Document.deleted.is_(False))

        stmt = (
            select(func.count(Chunk.id))
            .join(Document, Chunk.document_id == Document.id)
            .where(*filters)
        )

        return db.scalar(stmt)


    def get_chunk_by_id(self, db, *, id):
        filters = [Chunk.id == id, Chunk.deleted.is_(False)]
        stmt = (
            select(Chunk)
            .where(*filters)
        )
        return db.scalar(stmt)


    def get_ids_belong_to_org(self, db, ids, org_id):
        filters = [Chunk.id.in_(ids), Bot.org_id == org_id, Chunk.deleted.is_(False)]
        stmt = (
            select(Chunk.id)
            .join(Document, onclause=(Document.id == Chunk.document_id) & (Document.deleted.is_(False)))
            .join(Bot, onclause=Document.bot_id == Bot.id)
            .where(*filters)
        )
        return db.scalars(stmt).all()


    def delete(self, db: Session, *, ids):
        filters = [Chunk.id.in_(ids)]
        self.soft_delete(db, filters=filters)

    def get_point_ids(self, db, ids):
        filters = [Chunk.id.in_(ids), Chunk.deleted.is_(False)]
        stmt = select(Chunk.point_id).where(*filters)
        return db.scalars(stmt).all()

    def get_pointes_ids_by_document_ids(self, db, document_ids):
        filters = [Chunk.document_id.in_(document_ids), Chunk.deleted.is_(False)]
        stmt = select(Chunk.point_id).where(*filters)
        return db.scalars(stmt).all()

    def delete_by_document_ids(self, db, document_ids):
        filters = [
            Chunk.document_id.in_(document_ids),
            Chunk.deleted.is_(False)
        ]
        self.soft_delete(db, filters=filters)
