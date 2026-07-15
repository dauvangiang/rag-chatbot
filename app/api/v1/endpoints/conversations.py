import uuid
from collections import defaultdict
from typing import List, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api import deps
from app.core.exceptions import BadRequestError, NotFoundError
from app.models import User
from app.schemas.base import BaseResponse
from app.schemas.conversation import ConversationInDB, ConversationUpdate, ConversationDelete
from app.schemas.document import DocumentShort
from app.schemas.enums import SenderType
from app.schemas.message import MessageInDB, Message as MessageSchema
from app.services.bot_service import BotService
from app.services.conversation_service import ConversationService
from app.services.message_service import MessageService

router = APIRouter()
conversation_service = ConversationService()
message_service = MessageService()
bot_service = BotService()


@router.get("/list", response_model=BaseResponse[List[ConversationInDB]])
def get_conversations(
        db: Session = Depends(deps.get_db),
        current_user: User = Depends(deps.get_current_user),
        bot_id: int = Query(None, alias="botId"),
        skip: int = 0,
        limit: int = 20,
):
    """
    Get conversations of current user
    """
    if bot_id:
        bot = bot_service.get_bot_id(db, id=bot_id, org_id=current_user.org_id)
        if not bot:
            raise NotFoundError("bot_not_exist")

    total = conversation_service.count(db, user_id=current_user.id, bot_id=bot_id)
    conversations = conversation_service.get_conversations(db, user_id=current_user.id, bot_id=bot_id, skip=skip, limit=limit)
    return BaseResponse(
        total=total,
        skip=skip,
        limit=limit,
        data=conversations
    )


@router.get("/{uid}/messages", response_model=BaseResponse[List[Any]])
def get_messages_by_conversation(
        *,
        db: Session = Depends(deps.get_db),
        current_user: User = Depends(deps.get_current_user),
        uid: uuid.UUID,
        skip: int = 0,
        limit: int = 100,
):
    results = message_service.get_messages(db, conversation_uid=uid, skip=skip, limit=limit)

    messages_map = {}  # message_id -> Message object
    # message_id -> document_id -> set(pages)
    pages_map = defaultdict(lambda: defaultdict(set))
    documents_map = {}  # document_id -> Document

    for message, document, pages in results:
        if message.id not in messages_map:
            messages_map[message.id] = MessageSchema.model_validate(
                {**message.__dict__}
            )

        # chỉ xử lý citation khi document tồn tại
        if document is None:
            continue

        documents_map[document.id] = document

        if pages is not None:
            pages_map[message.id][document.id].update(pages)

    for msg_id, doc_pages in pages_map.items():
        citations = []

        for doc_id, pages in doc_pages.items():
            doc = documents_map.get(doc_id)
            if not doc:
                continue

            citations.append(
                DocumentShort(
                    id=doc.id,
                    title=doc.title,
                    source=doc.source,
                    pages=sorted(pages)
                )
            )

        messages_map[msg_id].citations = citations

    return BaseResponse(
        total=100,
        skip=skip,
        limit=limit,
        data=list(messages_map.values()),
    )


@router.post("/update", response_model=BaseResponse[ConversationInDB])
def update_conversation(
        *,
        db: Session = Depends(deps.get_db),
        current_user: User = Depends(deps.get_current_user),
        conversation_in: ConversationUpdate,
):
    if not conversation_in.uuid:
        raise BadRequestError(detail="uid_is_required")

    conversation_db = conversation_service.get_by_uid_and_user_id(db, uid=conversation_in.uid, user_id=current_user.id)
    if conversation_db is None:
        raise BadRequestError(detail="id_not_found")

    conversation = conversation_service.update(db, db_obj=conversation_db, obj_in=conversation_in)
    db.commit()
    return BaseResponse(data=conversation)


@router.post("/update_title", response_model=BaseResponse[ConversationInDB])
def update_conversation_title(
        *,
        db: Session = Depends(deps.get_db),
        current_user: User = Depends(deps.get_current_user),
        conversation_in: ConversationUpdate,
):
    if not conversation_in.uuid:
        raise BadRequestError(detail="uid_is_required")

    conversation_db = conversation_service.get_by_uid_and_user_id(db, uid=conversation_in.uid, user_id=current_user.id)
    if conversation_db is None:
        raise BadRequestError(detail="id_not_found")

    obj_in = ConversationUpdate(title=conversation_in.title)
    conversation = conversation_service.update(db, db_obj=conversation_db, obj_in=obj_in)
    db.commit()
    return BaseResponse(data=conversation)


@router.post("/delete", response_model=BaseResponse)
def delete_conversations(
        *,
        db: Session = Depends(deps.get_db),
        current_user: User = Depends(deps.get_current_user),
        request: ConversationDelete,
):
    if not request.uids or len(request.uids) == 0:
        raise BadRequestError(detail="uid_is_required")

    conversation_uids_belong_to_current_user = conversation_service.get_uids_belong_to_user(db, user_id=current_user.id, conversation_uids=request.uids)
    message_service.soft_delete_by_conversations(db, conversation_uids=conversation_uids_belong_to_current_user)
    conversation_service.soft_delete(db, user_id=current_user.id, uids=conversation_uids_belong_to_current_user)

    db.commit()
    return BaseResponse(data=request.uids)


@router.get("/search", response_model=BaseResponse[list[ConversationInDB]])
def search_conversation(
        *,
        db: Session = Depends(deps.get_db),
        current_user: User = Depends(deps.get_current_user),
        search_keyword: str = None,
):
    if not search_keyword:
        return BaseResponse(data=[])

    conversations = conversation_service.search_conversation(db, user_id=current_user.id, search_keyword=search_keyword)
    return BaseResponse(data=conversations)
