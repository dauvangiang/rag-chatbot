from datetime import datetime

from qdrant_client.common.client_exceptions import QdrantException

from app.core.celery import celery_app
import logging, asyncio, uuid

from app.core.redis_client import publish_document_event
from app.schemas.conversation import ConversationUpdate
from app.schemas.chunk import ChunkCreate
from app.schemas.message_chunk import MessageChunkCreate
from app.schemas.llm_log import LLMLogCreate
from app.schemas.document import DocumentUpdate
from app.schemas.llm import GeminiResponse
from app.schemas.enums import StageLLM, DocumentStatus
from app.services.chunk_service import ChunkService
from app.services.conversation_service import ConversationService
from app.services.document_service import DocumentService
from app.services.bot_service import BotService
from sqlalchemy.orm import Session
from typing import Union
import json
from app.rag.doc_preprocessor import run
from app.rag.qdrant_client_custom import qdrant_client
from app.core.database import SessionLocal
from app.schemas.enums import SenderType, MessageStatus
from app.schemas.message import MessageCreate
from app.services.llm_log_service import LLMLogService
from app.services.message_chunk_service import MessageChunkService
from app.services.message_service import MessageService

logger = logging.getLogger(__name__)
document_service = DocumentService()
bot_service = BotService()
message_service = MessageService()
conversation_service = ConversationService()
chunk_service = ChunkService()
message_chunk_service = MessageChunkService()
llm_log_service = LLMLogService()
BATCH_SIZE = 3


def _get_db() -> Session:
    return SessionLocal()


@celery_app.task(bind=True, autoretry_for=(TimeoutError, QdrantException), retry_backoff=True, retry_kwargs={"max_retries": 2})
def train_bot_task(self, bot_id: int, org_id: int, document_id: int):
    from app.rag import embedder
    from qdrant_client.http.models import SparseVector
    db = _get_db()

    bot = bot_service.get_by_id_and_org_id(db, id=bot_id, org_id=org_id)
    document = document_service.get_document_by_id_and_bot_id(db, document_id=document_id, bot_id=bot_id)
    if document.status != DocumentStatus.PROCESSING:
        logger.info(f"Document {document.id} is being processed by another task")
        return

    chunks_create = []
    try:
        logger.info(f"Start training bot {bot_id} - document id {document_id}")
        logger.info(f"============= {document.title} ===========")

        # todo: Chia %
        chunks = run(model=str(bot.model), src=document.source, overwrite=True, to_console=True)

        batches = [chunks[i:i + BATCH_SIZE] for i in range(0, len(chunks), BATCH_SIZE)]

        for batch_idx, batch in enumerate(batches):
            text_batch = [chunk_dict["text"] for chunk_dict in batch]
            # dense_vectors = embedder.get_dense_embedding(text_batch, type="DOCUMENT")
            # sparse_vectors = embedder.get_sparse_embedding(text_batch)
            # colbert_vectors = embedder.get_colbert_embedding(text_batch)

            dense_batch, sparse_batch, colbert_batch = embedder.get_embeddings(text_batch)

            vectors = []
            for dense, sparse, colbert, chunk in zip(dense_batch, sparse_batch, colbert_batch, batch):
                sparse_ = SparseVector(
                    indices=[int(k) for k in sparse.keys()],
                    values=[float(v) for v in sparse.values()]
                )

                point_id = str(uuid.uuid4())
                vector = {
                    "id": point_id,
                    "vector": {
                        "dense": dense.tolist(),
                        "sparse": sparse_,
                        "late": colbert.tolist(),
                    },
                    "payload": {
                        "point_id": point_id,
                        "bot_id": bot_id,
                        "document_id": document_id,
                        "content": chunk.get("text"),
                        "created_at": datetime.now()
                    }
                }
                vectors.append(vector)
                chunks_create.append(ChunkCreate(
                    point_id=vector["id"], document_id=document_id, content=chunk.get("text"),
                    media_refs=chunk.get("image_paths"),
                    pages=chunk.get("pages")
                ))

            qdrant_client.upsert_vectors(vectors)

        chunk_service.create_multi(db, objs_in=chunks_create)
        document_service.update(db, db_obj=document, obj_in=DocumentUpdate(status=DocumentStatus.SUCCESS))
        db.commit()

        publish_document_event(bot_id, document_id, DocumentStatus.SUCCESS, progress=100)
    except Exception as e:
        db.rollback()
        document_service.update(db, db_obj=document, obj_in=DocumentUpdate(status=DocumentStatus.ERROR))
        db.commit()
        publish_document_event(bot_id, document_id, DocumentStatus.ERROR, progress=0)
        logger.exception(f"Error training bot {bot_id} with document_id {document_id}: {e}")

        # Xóa vector đã up lên qdrant
        delete_vectors_result = qdrant_client.delete_vectors([chunk.point_id for chunk in chunks_create])
        if not delete_vectors_result:
            logger.error(f"Failed to delete vectors for document {document_id}")
    finally:
        db.close()


@celery_app.task
def save_dialogue(conversation_uid: Union[str, uuid.UUID], question: str | None, answer: Union[dict, str]):
    db = _get_db()
    media_refs = None
    if isinstance(answer, dict):
        content = answer.get("content", json.dumps(answer))
        media_refs = ",".join(answer.get("image_paths", []))
    elif isinstance(answer, str):
        content = answer
    else:
        content = str(answer)

    try:
        messages = []

        if question:
            messages.append(
                MessageCreate(
                    conversation_uid=conversation_uid,
                    sender=SenderType.USER,
                    content=question,
                    status=MessageStatus.SUCCESS
                )
            )

        messages.append(
            MessageCreate(
                conversation_uid=conversation_uid,
                sender=SenderType.BOT,
                content=content,
                media_refs=media_refs,
                status=MessageStatus.SUCCESS  # TODO: Check status
            )
        )

        message_service.create_many(db, items=messages)
        db.commit()
    except Exception as e:
        logger.exception(f"Error Save message dialogue {conversation_uid}: {e}")
    finally:
        db.close()


@celery_app.task
def save_data(model, conv_uid: Union[str, uuid.UUID], question: str | None, response_json: str, scores: list, refs: list, latency_ms: int):
    db = _get_db()

    try:
        response = GeminiResponse.model_validate_json(response_json)
        target_ids = [s[0] for s in scores]
        chunks_raw = chunk_service.get_chunks_by_point_ids(db, target_ids)
        chunks = [row[0] for row in chunks_raw]
        chunks.sort(key=lambda x: target_ids.index(x.point_id))

        # update conv
        conversation = conversation_service.get_by_uid(db, uid=conv_uid)
        if conversation:
            conv_update = ConversationUpdate(id=conversation.id, last_message_at=datetime.now())
            if conversation.title is None or conversation.title in ["New chat", "New conversation"]:
                conv_update.title = response.topic
            conversation_service.update(db, db_obj=conversation, obj_in=conv_update)
        else:
            logger.error(f"Conversation {conv_uid} not found")

        # save messages
        messages = [
            MessageCreate(
                conversation_uid=conv_uid,
                sender=SenderType.USER,
                content=question,
                status=MessageStatus.SUCCESS
            ),
            MessageCreate(
                conversation_uid=conv_uid,
                sender=SenderType.BOT,
                content=response.content,
                media_refs=refs,
                status=MessageStatus.SUCCESS  # TODO: Check status
            )
        ]
        messages = message_service.create_many(db, items=messages)

        # save message_chunk
        message_chunks = [
            MessageChunkCreate(question_id=messages[0].id, answer_id=messages[1].id, chunk_id=chunk.id, score=scores[i-1][1])
            for i, chunk in enumerate(chunks, start=1)
        ]
        message_chunk_service.create_multi(db, objs_in=message_chunks)

        # save llm log
        llm_log = LLMLogCreate(
            message_id=messages[0].id, # response này cho câu hỏi nào của user
            model=model,
            stage=StageLLM.GENERATE,
            raw_response=response_json,
            latency_ms=latency_ms,
            status=MessageStatus.SUCCESS
        )
        llm_log_service.create(db, obj_in=llm_log)
        db.commit()
    except Exception as e:
        logger.exception(f"Error save data for conversation uuid: {conv_uid}")
    finally:
        db.close()


@celery_app.task
def update_vector_points(point_id: str, content: str):
    logger.info(f"Update vector point {point_id}")
    from app.rag.qdrant_client_custom import qdrant_client
    from qdrant_client.http.models import SparseVector
    from app.rag import embedder

    try:
        point = qdrant_client.search_by_id(point_id)
        if not point:
            logger.info(f"point {point_id} not found")
            return

        payload = point.payload or {}
        payload.update({
            "point_id": point_id,
            "content": content,
            "created_at": datetime.now()
        })

        # dense_vector = embedder.get_dense_embedding([content], type="DOCUMENT")[0]
        # sparse_vector = embedder.get_sparse_embedding([content])[0]
        # colbert_vector = embedder.get_colbert_embedding([content])[0]
        dense, sparse, colbert = embedder.get_embeddings([content])
        sparse_ = SparseVector(
            indices=[int(k) for k in sparse[0].keys()],
            values=[float(v) for v in sparse[0].values()]
        )

        point_struct = {
            "id": point_id,
            "vector": {
                "dense": dense[0].tolist(),
                "sparse": sparse_,
                "late": colbert[0].tolist(),
            },
            "payload": payload
        }

        qdrant_client.upsert_vectors([point_struct])
    except Exception as e:
        logger.exception(f"Error update vector points {point_id}: {e}")


@celery_app.task
def delete_points(point_ids: list):
    logger.info(f"Delete points {point_ids}")
    from app.rag.qdrant_client_custom import qdrant_client
    result = qdrant_client.delete_vectors(point_ids)
    if result:
        logger.info(f"Deleted vector points {point_ids}")
    else:
        logger.info(f"Failed to delete vector points {point_ids}")


@celery_app.task
def delete_point_by_bot_ids(bot_ids: list):
    logger.info(f"Delete points by bot id {bot_ids}")
    from app.rag.qdrant_client_custom import qdrant_client
    result = qdrant_client.delete_vectors_by_bot_ids(bot_ids)
    if result:
        logger.info(f"Deleted vector points by bot id {bot_ids}")
    else:
        logger.info(f"Failed to delete vector points by bot id {bot_ids}")