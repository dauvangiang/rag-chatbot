import json

import redis
from app.core.config import settings
from app.schemas.enums import DocumentStatus

client: redis.Redis | None = None

def get_redis():
    global client
    if client is None:
        client = redis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
            socket_connect_timeout=5000,
            socket_timeout=5000
        )
    return client

def close_redis():
    global client
    if client:
        client.close()
        client = None

def publish_document_event(bot_id: int, document_id: int, status: DocumentStatus, progress: int):
    global client
    if client is None:
        client = get_redis()

    event = {
        "id": document_id,
        "status": status,
        "progress": progress,
    }
    channel = f"bot:{bot_id}:document:{document_id}"
    client.publish(channel, json.dumps(event))
