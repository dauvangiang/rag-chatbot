from app.models import MessageChunk
from app.schemas.message_chunk import MessageChunkCreate, MessageChunkUpdate
from app.services.base_service import BaseService


class MessageChunkService(BaseService[MessageChunk, MessageChunkCreate, MessageChunkUpdate]):
    def __init__(self):
        super().__init__(MessageChunk)

