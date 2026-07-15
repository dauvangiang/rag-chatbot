import asyncio
import mimetypes
import logging
from datetime import datetime
from typing import Any, Optional, List
from urllib.parse import quote

from botocore.exceptions import ClientError
from fastapi import APIRouter, Depends, UploadFile, File, Form, Query
from sqlalchemy.orm import Session
from pathlib import Path

from starlette.responses import StreamingResponse

from app.api import deps
from app.core import redis_client
from app.core.exceptions import BadRequestError, NotFoundError, ServerError
from app.models import Organization, User
from app.schemas.base import BaseResponse
from app.rag.qdrant_client_custom import qdrant_client
from app.schemas.enums import DocumentStatus
from app.services.auth_service import AuthService
from app.services.chunk_service import ChunkService
from app.services.document_service import DocumentService
from app.services.bot_service import BotService
from app.schemas.document import DocumentCreate, Document as DocumentSchema, DocumentDeleteRequest, DocumentUpdate, DocumentReprocess
from app.schemas.enums import DocumentType
from app.storage.storage_service import get_storage
from app.utils.helpers import remove_diacritics
from app.worker.tasks import train_bot_task, delete_points

router = APIRouter()
auth_service = AuthService()
document_service = DocumentService()
bot_service = BotService()
logger = logging.getLogger(__name__)
chunk_service = ChunkService()


@router.post("/add", response_model=BaseResponse[DocumentSchema])
async def add_document(
        *,
        db: Session = Depends(deps.get_db),
        current_org: Organization = Depends(deps.get_current_org),
        title: Optional[str] = Form(None),
        description: Optional[str] = Form(None),
        bot_id: int = Form(),
        file: UploadFile = File(...),
):
    bot = bot_service.get_by_id_and_org_id(db, id=bot_id, org_id=current_org.id)
    if not bot:
        raise NotFoundError(detail="bot_not_exist")

    path = Path(file.filename)
    ext = path.suffix

    exts = {
        ".pdf": DocumentType.PDF,
        ".doc": DocumentType.DOCX,
        ".docx": DocumentType.DOCX,
    }
    doc_type = exts.get(ext)
    if doc_type is None:
        raise BadRequestError("unsupported_file_type")

    if not title:
        title = path.stem
    file_path = f"{current_org.id}/{datetime.now().strftime('%d%m%y')}/{title}{ext}"

    try:
        get_storage().upload(file_path, file)
        obj_in = DocumentCreate(
            type=doc_type,
            bot_id=bot_id,
            title=title,
            source=file_path,
            description=description,
        )
        document = document_service.create(db, obj_in=obj_in)
        db.commit()
        train_bot_task.delay(bot_id, current_org.id, document.id)
        return BaseResponse[DocumentSchema](data=document)
    except Exception as e:
        db.rollback()
        if isinstance(e, ClientError):
            raise ServerError(detail=f"Error uploading file: {str(e)}")
        raise e


@router.post("/reprocess", response_model=BaseResponse)
async def reprocess_document(
        *,
        db: Session = Depends(deps.get_db),
        current_org: Organization = Depends(deps.get_current_org),
        request: DocumentReprocess,
):
    logger.info(f"reprocessing document {request.document_id}")
    document = document_service.get_document_by_id(db, document_id=request.document_id, org_id=current_org.id)
    if not document:
        raise NotFoundError(detail="document_not_exist")

    document_service.update(db, db_obj=document, obj_in=DocumentUpdate(status=DocumentStatus.PROCESSING))
    db.commit()

    train_bot_task.delay(document.bot_id, current_org.id, document.id)

    return BaseResponse(description="processing")


@router.get("/list", response_model=BaseResponse[List[DocumentSchema]])
def get_documents(
        *,
        db: Session = Depends(deps.get_db),
        current_org: Organization = Depends(deps.get_current_org),
        skip: int = 0,
        limit: int = 20,
        bot_id: int = Query(None, alias="botId"),
        type: DocumentType = None,
        status: DocumentStatus = None,
        search: str = None,
) -> Any:
    if bot_id is not None:
        bot = bot_service.get_by_id_and_org_id(db, id=bot_id, org_id=current_org.id)
        if not bot:
            raise NotFoundError(detail="bot_not_exist")

    total = document_service.count(db, bot_id=bot_id, type=type, status=status, search=search)
    documents = document_service.get_documents(db, bot_id=bot_id, skip=skip, limit=limit, type=type, status=status, search=search)
    return BaseResponse[List[DocumentSchema]](
        total=total,
        skip=skip,
        limit=limit,
        data=documents
    )


@router.post("/delete", status_code=200)
def delete_documents(
        *,
        db: Session = Depends(deps.get_db),
        current_org: Organization = Depends(deps.get_current_org),
        request: DocumentDeleteRequest,
) -> Any:
    # bot_id = bot_service.get_bot_id(db, id=request.bot_id, org_id=current_org.id)
    # if not bot_id:
    #     raise NotFoundError("bot_not_exist")

    # Chạy nền để xóa vector points
    point_ids = chunk_service.get_pointes_ids_by_document_ids(db, request.document_ids)
    delete_points.delay(point_ids)

    document_service.delete(db, ids=request.document_ids)
    db.commit()
    return BaseResponse[List[int]](data=request.document_ids)


@router.get("/{document_id}/content")
def get_content(
        db: Session = Depends(deps.get_db),
        current_org: Organization = Depends(deps.get_current_org),
        document_id: int = None,
):
    document = document_service.get_document_by_id(db, document_id=document_id, org_id=current_org.id)
    if not document:
        raise NotFoundError("document_not_found")

    try:
        content = get_storage().download(document.source)
        if content is None:
            raise NotFoundError("no_content")

        content_type, _ = mimetypes.guess_type(document.source)
        if not content_type:
            content_type = "application/octet-stream"

        return StreamingResponse(
            content,
            media_type=content_type,
        )

    except Exception as e:
        logger.error("Get content failed: {}", e)
        raise BadRequestError("error")


@router.get("/content/{document_id}")
def get_content(
        *,
        db: Session = Depends(deps.get_db),
        current_user: User = Depends(deps.get_current_user),
        document_id: int
):
    document = document_service.get_document_by_id(db, document_id=document_id, org_id=current_user.org_id)
    if not document:
        raise NotFoundError("document_not_found")

    try:
        content = get_storage().download(document.source)
        if content is None:
            raise NotFoundError("no_content")

        content_type, _ = mimetypes.guess_type(document.source)
        if not content_type:
            content_type = "application/octet-stream"

        return StreamingResponse(
            content,
            media_type=content_type,
        )

    except Exception as e:
        logger.error("Get content failed: {}", e)
        raise BadRequestError("error")


@router.post("/update")
def update_document(
        *,
        db: Session = Depends(deps.get_db),
        current_org: Organization = Depends(deps.get_current_org),
        request: DocumentUpdate
):
    document = document_service.get_document_by_id(db, document_id=request.id, org_id=current_org.id)
    if not document:
        raise NotFoundError("document_not_exist")

    document_service.update(db, db_obj=document, obj_in=request)
    db.commit()
    return BaseResponse()


async def event_stream(bot_id: int, document_id: int):
    redis = redis_client.get_redis()
    pubsub = redis.pubsub()
    pubsub.subscribe(f"bot:{bot_id}:document:{document_id}")

    try:
        while True:
            message = pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
            if message:
                yield f"data: {message['data']}\n\n"
            await asyncio.sleep(0.01)
    finally:
        pubsub.close()


@router.get("/progress/{id}")
async def progress_sse(
        *,
        db: Session = Depends(deps.get_db),
        id: int
):
    document = document_service.get_document_by_id(db, document_id=id)
    if not document:
        raise NotFoundError("document_not_exist")

    return StreamingResponse(event_stream(document.bot_id, id), media_type="text/event-stream")
