import base64
import hashlib
import secrets
import string
from pathlib import Path
from typing import Any, Dict
import json
from datetime import datetime

import unicodedata


def generate_random_string(length: int = 32) -> str:
    """Generate a random string of specified length."""
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def hash_string(text: str) -> str:
    """Create SHA256 hash of a string."""
    return hashlib.sha256(text.encode()).hexdigest()


def serialize_datetime(obj: Any) -> Any:
    """JSON serializer for datetime objects."""
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


def safe_json_loads(json_str: str, default: Any = None) -> Any:
    """Safely load JSON string with fallback."""
    try:
        return json.loads(json_str)
    except (json.JSONDecodeError, TypeError):
        return default


def project_root() -> Path:
    """
    Get root directory of current directory. (thư mục chứa /app)
    """
    return Path(__file__).resolve().parents[2]


def file_to_base64(path: Path | str) -> str | None:
    if path is None:
        return None
    path = Path(path)
    if not path.exists() or not path.is_file():
        print(f"⚠️ Cảnh báo: File ảnh không tồn tại tại đường dẫn: {path}")
        return None

    try:
        with open(path, "rb") as image_file:
            # Đọc toàn bộ nội dung file (bytes)
            image_bytes = image_file.read()

            # 3. Encode bytes thành chuỗi Base64
            base64_encoded_data = base64.b64encode(image_bytes)
            return base64_encoded_data.decode('utf-8')
    except IOError as e:
        print(f"❌ Lỗi I/O khi đọc file {path}: {e}")
    except Exception as e:
        print(f"❌ Lỗi không xác định khi xử lý file {path}: {e}")


def remove_diacritics(text: str) -> str:
    """Chuyển tiếng Việt có dấu thành không dấu"""
    nfkd_form = unicodedata.normalize('NFKD', text)
    return "".join([c for c in nfkd_form if not unicodedata.combining(c)])


class ResponseFormatter:
    """Standardized API response formatter."""

    @staticmethod
    def success(data: Any = None, message: str = "Success") -> Dict[str, Any]:
        return {
            "success": True,
            "message": message,
            "data": data
        }

    @staticmethod
    def error(message: str = "Error", code: str = "GENERAL_ERROR") -> Dict[str, Any]:
        return {
            "success": False,
            "message": message,
            "error_code": code
        }

    @staticmethod
    def paginated(
            data: list,
            page: int,
            per_page: int,
            total: int,
            message: str = "Success"
    ) -> Dict[str, Any]:
        return {
            "success": True,
            "message": message,
            "data": data,
            "pagination": {
                "page": page,
                "per_page": per_page,
                "total": total,
                "pages": (total + per_page - 1) // per_page
            }
        }
