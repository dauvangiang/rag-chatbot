import json
import logging
import time
import uuid
from abc import abstractmethod, ABC
from typing import Optional, Any

from google import genai
from google.genai.types import Content, Part, GenerateContentConfig, ThinkingConfig
from openai import AsyncOpenAI
from sqlalchemy.orm import Session
from partialjson.json_parser import JSONParser

from app.core.config import settings
from app.core.database import SessionLocal
from app.schemas.enums import SenderType, ModelType
from app.schemas.llm import GeminiResponse
from app.services.chunk_service import ChunkService

logger = logging.getLogger(__name__)
chunk_service = ChunkService()
parser = JSONParser()

TOPIC = 'topic'
TOPIC_TAG = '[TOPIC]'
CONTENT = 'content'
CONTENT_TAG = '[CONTENT]'
REFS = 'refs'
REFS_TAG = '[REFS]'
CITATION = 'citation'
CITATION_TAG = '[CITATION]'
ERROR_TAG = '[ERROR]'
DONE_TAG = '[DONE]'

def _get_db() -> Session:
    return SessionLocal()

class LLMService(ABC):
    @abstractmethod
    async def generate_answer(
            self,
            model: ModelType | str,
            question: str,
            conv_histories: list | None = None,
            sys_prompt: str | None = None,
            temperature: float = 0,
            max_output_tokens: int = 1000
    ) -> Any:
        pass

    @abstractmethod
    async def generate_answer_stream(
            self,
            model: ModelType | str,
            question: str,
            conv_histories: list | None = None,
            sys_prompt: str | None = None,
            temperature: float = 0.5,
            max_output_tokens: int = 1000
    ):
        pass

    @abstractmethod
    def count_tokens(self, model: str, content: str):
        return 0


class GeminiService(LLMService):
    def __init__(self):
        self.__client = genai.Client(api_key=settings.GEMINI_API_KEY)

    def __get_contents(self, conv_histories, question):
        contents = []
        if conv_histories:
            contents.extend([
                Content(
                    role="user" if msg["sender"] == SenderType.USER else "model",
                    parts=[Part.from_text(text=msg["content"])],
                )
                for msg in conv_histories
            ])

        contents.append(
            Content(role="user", parts=[Part.from_text(text=question)])
        )

        return contents

    def __get_generate_content_request(self, model, question, conv_histories, sys_prompt, temperature, max_output_tokens):
        contents = self.__get_contents(conv_histories, question)
        return {
            'model': model, 'contents': contents,
            'config': GenerateContentConfig(
                system_instruction=sys_prompt,
                thinking_config=ThinkingConfig(thinking_budget=0),  # Disables thinking
                temperature=temperature,
                max_output_tokens=max_output_tokens,
                response_mime_type="application/json",
                response_schema=GeminiResponse.model_json_schema()
            )
        }


    def count_tokens(self, model: str, content: str):
        return self.__client.models.count_tokens(model=model, contents=content).total_tokens

    async def generate_answer(
            self,
            model: ModelType | str,
            question: str,
            conv_histories: list | None = None,
            sys_prompt: str | None = None,
            temperature: float = 0,
            max_output_tokens: int = 1000
    ) -> GeminiResponse:
        response = self.__client.models.generate_content(
            **self.__get_generate_content_request(model, question, conv_histories, sys_prompt, temperature, max_output_tokens)
        )
        result = GeminiResponse.model_validate_json(response.text)
        return result

    async def generate_answer_stream(
            self,
            model: ModelType | str,
            question: str,
            conv_histories: list | None = None,
            sys_prompt: str | None = None,
            temperature: float = 0,
            max_output_tokens: int = 1000
    ):
        try:
            return self.__client.models.generate_content_stream(
                **self.__get_generate_content_request(model, question, conv_histories, sys_prompt, temperature, max_output_tokens)
            )
        except Exception as e:
            logger.exception("Error connect llm")
            return None


class OpenAIService(LLMService):
    def __init__(self):
        self.__client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    def count_tokens(self, model: str, content: str):
        return 0

    async def generate_answer(
            self,
            model: ModelType | str,
            question: str,
            conv_histories: list | None = None,
            sys_prompt: str | None = None,
            temperature: float = 0,
            max_output_tokens: int = 1000
    ):
        pass

    async def generate_answer_stream(
            self,
            model: ModelType | str,
            question: str,
            conv_histories: list | None = None,
            sys_prompt: str | None = None,
            temperature: float = 0,
            max_output_tokens: int = 1000
    ):
        pass


def get_llm_service():
    service = settings.LLM_SERVICE
    match service:
        case "GEMINI":
            return GeminiService()
        case "OPENAI":
            return OpenAIService()
        case _:
            raise Exception(f"Unknown service: {service}")

llm_client = get_llm_service()