from typing import List, Any

from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends

from app.api import deps
from app.core.exceptions import BadRequestError, NotFoundError
from app.models import Organization
from app.schemas.enums import DocumentType
from app.schemas.base import BaseResponse
from app.services import AuthService
from app.services.bot_service import BotService
from app.services.chunk_service import ChunkService
from app.services.document_service import DocumentService
from app.schemas.bot_document import BotDocument as BotDocumentSchema, BotDocumentCreate, BotDocumentUpdate, BotDocumentsCreate, BotDocumentDelete

router = APIRouter()
auth_service = AuthService()
document_service = DocumentService()
bot_service = BotService()
chunk_service = ChunkService()


@router.post("/add", response_model=BaseResponse[List[BotDocumentSchema]])
def add_bot_document(
        *,
        db: Session = Depends(deps.get_db),
        current_org: Organization = Depends(deps.get_current_org),
        bot_in: BotDocumentCreate,
) -> Any:
    """
    Create new bot_document by user
    """
    bot_id = bot_service.get_bot_id(db, id=bot_in.bot_id, org_id=current_org.id)
    if not bot_id:
        raise NotFoundError("bot_not_found")

    existing_ids = document_service.get_existing_document_ids(db, [bot_in.document_id], org_id=current_org.id)
    if len(existing_ids) != len(bot_in.document_ids):
        missing_ids = list(set(bot_in.document_ids) - set(existing_ids))
        raise BadRequestError(detail=f"Document(s) not found: {missing_ids}")

    already_linked_ids = bot_document_service.get_existing_document_ids_by_bot(
        db=db,
        bot_id=bot_in.bot_id,
        document_ids=[bot_in.document_id]
    )

    new_doc_ids = [bot_in.document_id if bot_in.document_id not in already_linked_ids else None]

    new_doc_bots = [
        BotDocumentUpdate(bot_id=bot_in.bot_id, document_id=doc_id)
        for doc_id in new_doc_ids
    ]

    result = bot_document_service.create_multiple_document_bot(db, document_bots=new_doc_bots) if new_doc_bots else []

    return BaseResponse[List[BotDocumentSchema]](data=result)


@router.get("/list", response_model=BaseResponse[Any])
def list_bot_documents(
        db: Session = Depends(deps.get_db),
        current_org: Organization = Depends(deps.get_current_org),
        skip: int = 0,
        limit: int = 20,
        bot_id: int = None,
        doc_type: DocumentType = None,
        trained: bool = None,
        search: str = None,
) -> Any:
    if bot_id is None:
        raise BadRequestError("bot_id_required")

    # Check xem bot_id có thuộc quyền quản lý của curent_org không
    bot_id = bot_service.get_bot_id(db, id=bot_id, org_id=current_org.id)
    if not bot_id:
        raise NotFoundError("bot_not_found")

    total = bot_document_service.count(db, bot_id=bot_id, doc_type=doc_type, trained=trained, search=search)
    bot_documents = bot_document_service.get_bot_documents(db, bot_id=bot_id, skip=skip, limit=limit, doc_type=doc_type, trained=trained, search=search)
    return BaseResponse(
        total=total,
        skip=skip,
        limit=limit,
        data=bot_documents
    )


@router.post("/add-list", response_model=BaseResponse[List[BotDocumentSchema]])
def add_bot_documents(
        *,
        db: Session = Depends(deps.get_db),
        current_org: Organization = Depends(deps.get_current_org),
        request: BotDocumentsCreate,
) -> Any:
    """
    Create new bot_document by user
    """
    bot_id = bot_service.get_bot_id(db, id=request.bot_id, org_id=current_org.id)
    if not bot_id:
        raise NotFoundError("bot_not_found")

    existing_ids = document_service.get_existing_document_ids(db, request.document_ids, org_id=current_org.id)
    if len(existing_ids) != len(request.document_ids):
        missing_ids = list(set(request.document_ids) - set(existing_ids))
        raise BadRequestError(detail=f"Document(s) not found: {missing_ids}")

    already_linked_ids = bot_document_service.get_existing_document_ids_by_bot(
        db=db,
        bot_id=request.bot_id,
        document_ids=request.document_ids
    )

    new_doc_ids = [doc_id for doc_id in request.document_ids if doc_id not in already_linked_ids]

    new_doc_bots = [
        BotDocumentUpdate(bot_id=request.bot_id, document_id=doc_id)
        for doc_id in new_doc_ids
    ]

    result = bot_document_service.create_multiple_document_bot(db, document_bots=new_doc_bots) if new_doc_bots else []
    db.commit()
    return BaseResponse[List[BotDocumentSchema]](data=result)