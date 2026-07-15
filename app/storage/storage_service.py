import logging
import shutil
from abc import abstractmethod, ABC
from pathlib import Path
from typing import BinaryIO

import boto3
from botocore.exceptions import ClientError
from fastapi import UploadFile

from app.core.config import settings

storage = settings.STORAGE
logger = logging.getLogger(__name__)


class StorageService(ABC):
    @abstractmethod
    def upload(self, path: Path | str, file: UploadFile) -> Path | None:
        pass

    @abstractmethod
    def download(self, path: Path | str):
        pass

    def remove(self, path: Path | str) -> bool:
        pass


class LocalStorage(StorageService):
    def __init__(self):
        self.upload_dir = Path(settings.UPLOAD_DIR)

    def upload(self, path: Path | str, file: UploadFile) -> Path | None:
        full_path = self.upload_dir / path
        directory = full_path.parent
        directory.mkdir(parents=True, exist_ok=True)

        try:
            with open(full_path, "wb") as f:
                shutil.copyfileobj(file.file, f)
            return path
        except Exception as e:
            logger.error(f"Failed to upload {path}: {e}")
            return None
        finally:
            file.file.close()

    def download(self, path: Path | str):
        logger.info(f"Downloading {path}")
        full_path = self.upload_dir / path
        if not full_path.is_file():
            logger.error(f"Path is not file: {path}")
            return None
        try:
            file_stream: BinaryIO = open(full_path, 'rb')
            return file_stream
        except FileNotFoundError:
            # Lỗi này đã được xử lý ở bước path.is_file(), nhưng vẫn nên giữ.
            logger.error(f"File not found at path: {path}")
            return None
        except Exception as e:
            logger.error(f"Failed to download {path}: {e}")
            return None

    def remove(self, path: Path | str) -> bool:
        full_path = self.upload_dir / path
        try:
            # Kiểm tra xem đường dẫn có trỏ đến một tệp hay không
            # (để tránh xóa thư mục nhầm lẫn)
            if full_path.is_file():
                # Sử dụng unlink() để xóa tệp (giống như os.remove())
                path.unlink()
                return True
            else:
                # Nếu tệp không tồn tại, ta vẫn xem là thành công (vì mục tiêu là tệp biến mất)
                return True
        except FileNotFoundError:
            return True
        except Exception as e:
            logger.error(f"Remove error: An unexpected error occurred: {e}")
            return False


class S3Storage(StorageService):
    def __init__(self):
        self.client = boto3.client(
            "s3",
            aws_access_key_id=settings.S3_ACCESS_KEY,
            aws_secret_access_key=settings.S3_SECRET_KEY,
            region_name=settings.S3_REGION
        )
        logger.info("S3 connected")

    def upload(self, path: Path | str, file: UploadFile):
        try:
            if hasattr(file, "file"):
                file_obj = file.file
            else:  # đã là file-like (open local file)
                file_obj = file
            self.client.upload_fileobj(file_obj, settings.S3_BUCKET_NAME, path)
            logger.info("Upload successfully!")
            return path
        except ClientError as e:
            logger.error("Upload error: {}".format(e))
            return None

    def download(self, path: Path | str):
        path = str(path)
        try:
            response = self.client.get_object(Bucket=settings.S3_BUCKET_NAME, Key=path)
            return response["Body"]
        except ClientError as e:
            logger.error("Download error: {}".format(e))
            return None

    def remove(self, path: Path | str) -> bool:
        try:
            self.client.delete_object(Bucket=settings.S3_BUCKET_NAME, Key=str(path))
            return True
        except ClientError as e:
            logger.error("Remove error: {}".format(e))
            return False


def get_storage():
    match storage:
        case "S3":
            return S3Storage()
        case "LOCAL" | _:
            return LocalStorage()
