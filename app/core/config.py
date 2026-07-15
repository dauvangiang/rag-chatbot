from typing import List, Optional, Union
from zoneinfo import ZoneInfo

from pydantic import AnyHttpUrl, EmailStr, validator
from pydantic_settings import BaseSettings
import os
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    # API
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "FastAPI Backend"
    TIME_ZONE:ZoneInfo = ZoneInfo("Asia/Ho_Chi_Minh")

    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60*24*30))
    ALGORITHM: str = "HS256"

    # CORS
    BACKEND_CORS_ORIGINS: List[AnyHttpUrl] = []
    ALLOWED_HOSTS: List[str] = ["localhost", "127.0.0.1"]

    @validator("BACKEND_CORS_ORIGINS", pre=True)
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> Union[List[AnyHttpUrl], str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    # Database - Support both local and cloud databases
    DATABASE_URL: str = os.getenv("DATABASE_URL")

    # Redis - Support both local and cloud Redis
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    # Environment
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"

    # Vercel specific
    VERCEL_ENV: Optional[str] = os.getenv("VERCEL_ENV")

    # Email (for future use)
    SMTP_TLS: bool = True
    SMTP_PORT: Optional[int] = None
    SMTP_HOST: Optional[str] = None
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    EMAILS_FROM_EMAIL: Optional[EmailStr] = None
    EMAILS_FROM_NAME: Optional[str] = None

    # Super admin
    FIRST_SUPER_ADMIN: EmailStr = "admin@gmail.com"
    FIRST_SUPER_ADMIN_PASSWORD: str = "admin123"

    # Pagination
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100

    # LLM
    LLM_SERVICE: str = os.getenv("LLM_SERVICE")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY")

    # Qdrant
    QDRANT_URL: str = os.getenv("QDRANT_URL")
    QDRANT_API_KEY: str = os.getenv("QDRANT_API_KEY")
    COLLECTION_NAME: str = os.getenv("COLLECTION_NAME")
    EMBEDDING_VECTOR_SIZE: int = os.getenv("EMBEDDING_VECTOR_SIZE")
    TOP_K: int = os.getenv("TOP_K")
    CHUNK_SIZE: int = os.getenv("CHUNK_SIZE")
    OVERLAP: int = os.getenv("OVERLAP")
    SCORE_THRESHOLD: float = os.getenv("SCORE_THRESHOLD")
    MAX_OUTPUT_TOKENS: int = os.getenv("MAX_OUTPUT_TOKENS")
    TEMPERATURE: float = os.getenv("TEMPERATURE")

    # CELERY
    CELERY_BROKER_URL: str = os.getenv("CELERY_BROKER_URL")
    CELERY_RESULT_BACKEND: str = os.getenv("CELERY_RESULT_BACKEND")

    CUDA_VISIBLE_DEVICES: str = os.getenv("CUDA_VISIBLE_DEVICES")

    LIBRE_OFFICE: str = os.getenv("LIBRE_OFFICE")

    # Storage
    STORAGE: str = os.getenv("STORAGE")
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR")
    S3_ACCESS_KEY: str = os.getenv("S3_ACCESS_KEY")
    S3_SECRET_KEY: str = os.getenv("S3_SECRET_KEY")
    S3_BUCKET_NAME: str = os.getenv("S3_BUCKET_NAME")
    S3_REGION: str = os.getenv("S3_REGION")

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "allow"


settings = Settings()
