
from fastapi import APIRouter
from app.api.v1.endpoints import auth, admins, health, users, documents, bots, conversations, events, messages, chats, statistic, organizations, \
    chunks

api_router = APIRouter()
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(admins.router, prefix="/admin", tags=["admin"])
api_router.include_router(users.router, prefix="/user", tags=["user"])
api_router.include_router(documents.router, prefix="/document", tags=["document"])
api_router.include_router(bots.router, prefix="/bot", tags=["bot"])
api_router.include_router(conversations.router, prefix="/conversations", tags=["conversations"])
api_router.include_router(events.router, prefix="/events", tags=["events"])
api_router.include_router(messages.router, prefix="/message", tags=["messages"])
api_router.include_router(chats.router, prefix="/chats", tags=["chats"])
api_router.include_router(statistic.router, prefix="/statistic", tags=["auth"])
api_router.include_router(organizations.router, prefix="/organization", tags=["organization"])
api_router.include_router(chunks.router, prefix="/chunk", tags=["chunk"])