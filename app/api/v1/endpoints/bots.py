from typing import Any, List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api import deps
from app.core.exceptions import BadRequestError, NotFoundError
from app.models import User, Admin
from app.models.organization import Organization
from app.schemas.base import BaseResponse, IdsRequest
from app.services import AdminService
from app.services.auth_service import AuthService
from app.services.bot_service import BotService
from app.services.chunk_service import ChunkService
from app.services.document_service import DocumentService
from app.services.conversation_service import ConversationService
from app.services.message_service import MessageService
from app.schemas.bot import BotCreate, BotTraining, BotChatRequest, BotUpdate, BotChatResponse, \
    BotInDB as BotSchema, \
    Bot as BotDetailSchema, \
    BotWithDocumentCount
from app.schemas.enums import BotStatus, ModelType
from app.worker.tasks import delete_point_by_bot_ids

router = APIRouter()
auth_service = AuthService()
bot_service = BotService()
document_service = DocumentService()
conversation_service = ConversationService()
message_service = MessageService()
admin_service = AdminService()
chunk_service = ChunkService()


@router.get("/list", response_model=BaseResponse[List[BotWithDocumentCount]])
def get_bots(
        db: Session = Depends(deps.get_db),
        current_org: Organization = Depends(deps.get_current_org),
        skip: int = 0,
        limit: int = 20,
        active: bool | None = Query(None),
        search: str = None,
) -> Any:
    """
    Get bots
    """
    total = bot_service.count(db, org_id=current_org.id, active=active, search=search)
    bots = bot_service.get_bots(db, org_id=current_org.id, skip=skip, limit=limit, active=active, search=search)
    return BaseResponse(
        total=total,
        skip=skip,
        limit=limit,
        data=bots
    )


@router.get("/list-active", response_model=BaseResponse[List[BotSchema]])
def user_get_active_bots(
        db: Session = Depends(deps.get_db),
        current_user: User = Depends(deps.get_current_user)
) -> Any:
    bots = bot_service.get_active_bots(db, org_id=current_user.org_id)
    return BaseResponse[List[BotSchema]](data=bots)


@router.post("/create", response_model=BaseResponse[BotSchema])
def create_bot(
        *,
        db: Session = Depends(deps.get_db),
        current_org: Organization = Depends(deps.get_current_org),
        request: BotCreate,
) -> Any:
    bot_create = BotCreate(
        org_id=current_org.id,
        name=request.name,
        description=request.description,
        model=ModelType.GEMINI_2_5_FLASH,  # todo
        is_active=False
    )
    bot = bot_service.create(db, obj_in=bot_create)
    db.commit()
    return BaseResponse[BotSchema](data=bot)


@router.get("/{bot_id}/details", response_model=BaseResponse[BotDetailSchema])
def get_bot_by_id(
        bot_id: int,
        current_org: Admin = Depends(deps.get_current_org),
        db: Session = Depends(deps.get_db)
) -> Any:
    """
    Get detail bot by id
    """
    bot_detail = bot_service.get_bot_detail(db, id=bot_id, org_id=current_org.id)
    if not bot_detail:
        raise NotFoundError("bot_not_exist")

    documents = document_service.get_documents_belong_to_bot(db, bot_id=bot_id)

    bot = BotDetailSchema(
        id=bot_detail.id,
        org_id=bot_detail.org_id,
        name=bot_detail.name,
        description=bot_detail.description,
        model=bot_detail.model,
        is_active=bot_detail.is_active,
        documents=documents,
        created_at=bot_detail.created_at,
        updated_at=bot_detail.updated_at
    )
    return BaseResponse[BotDetailSchema](data=bot)


@router.post("/update", response_model=BaseResponse[BotSchema])
def update_bot_by_id(
        *,
        db: Session = Depends(deps.get_db),
        current_org: User = Depends(deps.get_current_org),
        bot_in: BotUpdate,
) -> Any:
    """
    Update bot by id
    """
    if bot_in.org_id is not None and bot_in.org_id != current_org.id:
        raise NotFoundError("company_not_found")

    bot = bot_service.get_by_id_and_org_id(db, id=bot_in.id, org_id=current_org.id)

    if not bot:
        raise NotFoundError("bot_not_found")

    update_data = bot_in.model_dump(exclude_unset=True, exclude={"id", "org_id"})
    for field, value in update_data.items():
        if field == 'is_active' and value and not bot.is_active: # bot đang tắt chỉ cho bật khi có tài liệu
            document_count = document_service.count_document_success(db, bot_id=bot.id)
            if document_count == 0:
                raise BadRequestError("bot_has_not_successfully_doc")
        setattr(bot, field, value)

    db.add(bot)
    db.commit()

    return BaseResponse[BotSchema](data=bot)


@router.post("/delete", response_model=BaseResponse)
def delete_bots(
        *,
        db: Session = Depends(deps.get_db),
        current_org: Organization = Depends(deps.get_current_org),
        request: IdsRequest,
) -> Any:
    ids = bot_service.get_ids(db, ids=request.ids, org_id=current_org.id)
    if not ids or len(ids) == 0:
        return BaseResponse(description="success")

    documents = document_service.get_by_bot_ids(db, bot_ids=ids)
    #Xóa hết chunk
    chunk_service.delete_by_document_ids(db, document_ids=[doc.id for doc in documents])
    document_service.delete_by_bot_ids(db, bot_ids=ids)
    bot_service.delete(db, ids=ids, org_id=current_org.id)
    db.commit()

    # call async task xóa hết vector trên qdrant)
    delete_point_by_bot_ids.delay(ids)

    return BaseResponse(description="delete_success")