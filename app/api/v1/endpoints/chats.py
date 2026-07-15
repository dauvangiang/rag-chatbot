import mimetypes
import time

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api import deps
from app.core.exceptions import NotFoundError, BadRequestError
from app.models import User, Message
from app.rag.rag_pipeline import RAGPipeline
from app.schemas.chat import ChatRequest
from app.schemas.conversation import ConversationCreate, ConversationUpdate
from app.services.bot_service import BotService
from app.services.chunk_service import ChunkService
from app.services.conversation_service import ConversationService
from app.services.message_chunk_service import MessageChunkService
from app.services.message_service import MessageService
from app.services.organization_service import OrganizationService
from app.storage.storage_service import get_storage

router = APIRouter()
message_service = MessageService()
bot_service = BotService()
conversation_service = ConversationService()
pipeline = RAGPipeline()
message_chunk_service = MessageChunkService()
chunk_service = ChunkService()
org_service = OrganizationService()


#todo: đang dùng API này
@router.post("/send")
async def send_message(
        *,
        db: Session = Depends(deps.get_db),
        user: User = Depends(deps.get_current_user),
        request: ChatRequest,
):
    start = int(time.time() * 1000)
    org = org_service.get_by_id(db, id=user.org_id)
    if not org:
        raise NotFoundError("org_not_exist")

    bot = bot_service.get_by_id_and_org_id(db, id=request.bot_id, org_id=user.org_id)
    if not bot:
        raise NotFoundError("bot_not_exist")
    if not bot.is_active:
        raise BadRequestError("bot_is_not_active")

    messages = []
    if request.conversation_uid:
        conversation = conversation_service.get_by_uid_and_user_id(db, user_id=user.id, uid=request.conversation_uid)
        if not conversation:
            raise NotFoundError("conversation_not_exist")
        if bot.id != conversation.bot_id:
            raise BadRequestError("conversation_belong_to_another_bot")

        messages = message_service.get_messages_v3(db, conversation_uid=conversation.uid)
    else:
        conversation = conversation_service.create(
            db,
            obj_in=ConversationCreate(user_id=user.id, bot_id=request.bot_id),
            refresh=True
        )

    bot_id, bot_model, bot_instruction = bot.id, bot.model, bot.instruction
    org_name = org.name
    conv_uid = str(conversation.uid)
    answer = pipeline.run(
        question=request.question,
        bot_id=bot_id, bot_model=bot_model, bot_instruction=bot_instruction,
        conv_histories=messages, conversation_uid=conv_uid,
        org=org_name,
        start=start,
        stream=True
    )
    db.commit()

    return StreamingResponse(answer, media_type="text/plain")


@router.get("/media")
def get_media(
    current_user: User = Depends(deps.get_current_user),
    path: str = Query()
):
    file_stream = get_storage().download(path)

    # Kiểm tra nếu hàm download trả về None (File không tồn tại hoặc lỗi)
    if file_stream is None:
        raise NotFoundError(detail="file_not_found")

    # Xác định loại file (media_type) dựa trên đường dẫn
    # Ví dụ: .jpg -> image/jpeg
    content_type, _ = mimetypes.guess_type(path)
    if not content_type:
        content_type = "application/octet-stream"

    return StreamingResponse(
        file_stream,
        media_type=content_type
    )