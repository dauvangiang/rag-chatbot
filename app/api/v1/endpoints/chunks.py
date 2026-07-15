import mimetypes
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, UploadFile, File
from fastapi.responses import StreamingResponse

from app.api import deps
from app.core.exceptions import NotFoundError
from app.models import Organization
from app.schemas.base import BaseResponse, IdsRequest
from app.schemas.chunk import ChunkDetail, ChunkUpdate
from app.services.bot_service import BotService
from app.services.chunk_service import ChunkService
from app.services.document_service import DocumentService
from app.storage.storage_service import get_storage
from app.worker.tasks import update_vector_points, delete_points

router = APIRouter()
bot_service = BotService()
document_service = DocumentService()
chunk_service = ChunkService()


@router.get("/list", response_model=BaseResponse[List[ChunkDetail]])
def get_chunks(
        *,
        db=Depends(deps.get_db),
        current_org=Depends(deps.get_current_org),
        bot_id: Optional[int] = Query(None, alias="botId"),
        document_id: Optional[int] = Query(None, alias="documentId"),
        search: Optional[str] = Query(None, alias="search"),
        start_date: Optional[datetime] = Query(None, alias="startDate"),
        end_date: Optional[datetime] = Query(None, alias="endDate"),
        skip: int = 0,
        limit: int = 20,
):
    # Check bot_id thuộc org hiện tại không
    if bot_id is not None:
        bot = bot_service.get_bot_id(db, id=bot_id, org_id=current_org.id)
        if bot is None:
            raise NotFoundError("bot_not_exist")

    # Check document_id thuộc org hiện tại không
    if document_id is not None:
        document = document_service.get_document_by_id_and_bot_id(db, document_id=document_id, bot_id=bot_id)
        if document is None:
            raise NotFoundError("document_not_exist")

    count = chunk_service.count(db, bot_id=bot_id, document_id=document_id, search=search, start_date=start_date, end_date=end_date)
    chunks = chunk_service.get_chunks(db, bot_id=bot_id, document_id=document_id, search=search, start_date=start_date, end_date=end_date, skip=skip,
                                      limit=limit)

    return BaseResponse[list[ChunkDetail]](
        data=chunks,
        total=count,
        skip=skip,
        limit=limit,
    )


@router.get("/media")
def get_media(
        current_org: Organization = Depends(deps.get_current_org),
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


@router.post("/media/upload", response_model=BaseResponse[str])
def upload_media(
        *,
        current_org = Depends(deps.get_current_org),
        file: UploadFile = File(...),
):
    file_path = f"{current_org.id}/{int(datetime.now().timestamp())}.jpg"
    get_storage().upload(file_path, file)
    return BaseResponse[str](data=file_path)

@router.post("/update")
def update_chunk(
        *,
        db = Depends(deps.get_db),
        current_org = Depends(deps.get_current_org),
        request: ChunkUpdate
):
    print(f"Media refs update: {request.media_refs}")
    chunk = chunk_service.get_chunk_by_id(db, id=request.id)
    if not chunk:
        raise NotFoundError("chunk_not_exist")

    if chunk.content != request.content:
        # update vector point
        update_vector_points.delay(chunk.point_id, request.content)

    chunk_service.update(db, db_obj=chunk, obj_in=request)
    db.commit()
    return BaseResponse()


@router.post("/delete", response_model=BaseResponse[List[int]])
def delete_chunks(
        *,
        db = Depends(deps.get_db),
        current_org = Depends(deps.get_current_org),
        request: IdsRequest
):
    ids = chunk_service.get_ids_belong_to_org(db, request.ids, current_org.id)

    # Delete in Qdrant
    point_ids = chunk_service.get_point_ids(db, ids)
    delete_points.delay(point_ids)

    # Delete in DB
    chunk_service.delete(db, ids=ids)
    db.commit()

    return BaseResponse[List[int]](data=ids)