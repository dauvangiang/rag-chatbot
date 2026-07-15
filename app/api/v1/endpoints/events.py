import asyncio
import json

from fastapi import APIRouter
from starlette.responses import StreamingResponse
from app.core import redis_client

router = APIRouter()


async def event_stream(bot_doc_id: int):
    redis = redis_client.get_redis()
    pubsub = redis.pubsub()
    pubsub.subscribe(f"bot:{bot_doc_id}:training-events")

    try:
        while True:
            message = pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
            # if message and message["type"] == "message":
            if message:
                yield f"data: {message['data']}\n\n"
            await asyncio.sleep(0.01)
    finally:
        pubsub.close()


@router.get("/bot-training/{bot_doc_id}")
async def sse(bot_doc_id: int):
    return StreamingResponse(event_stream(bot_doc_id), media_type="text/event-stream")


# SSE stream: giả lập tiến trình training bot
async def fake_training_stream(bot_id: str):
    for i in range(0, 101, 10):
        data = {
            "bot_id": bot_id,
            "status": "training" if i < 100 else "done",
            "progress": i,
            "message": f"Bot {bot_id} progress {i}%"
        }
        yield f"data: {json.dumps(data)}\n\n"
        await asyncio.sleep(1)  # giả lập delay 1s mỗi bước


@router.get("/train/{bot_id}")
async def train(bot_id: str):
    return StreamingResponse(fake_training_stream(bot_id), media_type="text/event-stream")
