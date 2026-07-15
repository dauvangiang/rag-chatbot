import os

from fastapi import APIRouter, Depends

import pandas as pd
import time
import json
from typing import List, Literal, Any

from google import genai
from google.genai.types import GenerateContentConfig, ThinkingConfig
from pydantic import BaseModel, Field
import logging

from sqlalchemy.orm import Session

from app.api import deps
from app.core.config import settings
from app.core.database import get_db
from app.llm.llm_service import llm_client
from app.rag.rag_pipeline import RAGPipeline
from app.schemas.base import BaseResponse
from app.schemas.llm import GeminiResponse
from app.services.bot_service import BotService
from app.services.message_service import MessageService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
router = APIRouter()
message_service = MessageService()
bot_service = BotService()
pipeline = RAGPipeline()

