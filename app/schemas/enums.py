from typing import TypeVar, Type, Union, Optional, Any

from sqlalchemy import String
from sqlalchemy.engine import Dialect
from sqlalchemy.types import TypeDecorator, Integer
import enum

TEnum = TypeVar("TEnum", bound=enum.Enum)


class BaseEnum(TypeDecorator):
    impl = Integer
    cache_ok = True

    def __init__(self, enum_cls: Type[TEnum], py_type: Type[Union[int, str]]):
        super().__init__()
        self.enum_cls = enum_cls
        self.py_type = py_type

    def load_dialect_impl(self, dialect):
        if self.py_type is int:
            return dialect.type_descriptor(Integer())
        else:
            return dialect.type_descriptor(String())

    # Python → DB
    def process_bind_param(self, value: Optional[Union[TEnum, int, str]], dialect: Dialect):
        if value is None: return None

        # Nếu là enum -> trả về enum.value
        if isinstance(value, self.enum_cls):
            return self.py_type(value.value)

        # Nếu đã đúng kiểu (int hoặc str) -> nhận
        if isinstance(value, self.py_type):
            return value

        if isinstance(value, str) and self.python_type is int:
            # cho phép: "PDF" -> DocumentTypeEnum.PDF -> 0
            try:
                return self.enum_cls[value].value
            except KeyError:
                pass

        raise ValueError(f"Invalid value {value} for enum {self.enum_cls.__name__}")

    # DB → Python
    def process_result_value(self, value, dialect):
        if value is None: return None

        try:
            return self.enum_cls(value)
        except Exception:
            raise ValueError(f"Unknown enum value {value} for {self.enum_cls.__name__}")

    def copy(self, **kw: Any):
        return BaseEnum(self.enum_cls, self.py_type)

    def __repr__(self) -> str:
        return f"BaseEnum({self.enum_cls.__name__}, {self.py_type.__name__})"


class DocumentType(int, enum.Enum):
    PDF = 0
    DOCX = 1
    TXT = 2
    PPTX = 3
    EXCEL = 4

    def label(self):
        return {
            self.PDF: "Tài liệu PDF",
            self.DOCX: "Tài liệu DOCX",
            self.TXT: "Tài liệu TXT",
            self.PPTX: "Tài liệu PPTX",
            self.EXCEL: "Tài liệu Excel"
        }[self]


class ModelType(str, enum.Enum):
    GPT_3_5_TURBO = 'gpt-3.5-turbo'
    GPT_4 = 'gpt-4'
    GPT_4O = 'gpt-4o'
    CLAUDE_OPUS = 'claude-3-opus-20240229'
    GEMINI_2_0_FLASH = 'gemini-2.0-flash'
    GEMINI_2_5_FLASH = 'gemini-2.5-flash'
    GEMINI_2_5_PRO = 'gemini-2.5-pro'

    def __str__(self):
        return self.value


class SenderType(str, enum.Enum):
    USER = 'user'
    BOT = 'bot'


class BotStatus(int, enum.Enum):
    INITIALIZING = 0
    TRAINING = 1
    TRAINED = 2

    def label(self):
        return {
            self.INITIALIZING: "Khởi tạo",
            self.TRAINING: "Đang training",
            self.TRAINED: "Đã training"
        }[self]


class BotLanguage(str, enum.Enum):
    ENG = 'en'
    VIE = 'vi'

    def label(self):
        return {
            self.ENG: "Tiếng Anh",
            self.VIE: "Tiếng Việt",
        }[self]

    def labelEng(self):
        return {
            self.ENG: "English",
            self.VIE: "Vietnamese",
        }[self]


class MessageStatus(int, enum.Enum):
    FAILED = 0
    SUCCESS = 1

class StageLLM(int, enum.Enum):
    REWRITE = 0
    GENERATE = 1


class DocumentStatus(int, enum.Enum):
    PROCESSING = 0
    SUCCESS = 1
    ERROR = 2