import logging
import os
import boto3
from dotenv import load_dotenv
from botocore.exceptions import ClientError

load_dotenv()

ACCESS_KEY = os.getenv("S3_ACCESS_KEY")
SECRET_KEY = os.getenv("S3_SECRET_KEY")
BUCKET_NAME = os.getenv("S3_BUCKET_NAME")
REGION_NAME = os.getenv("S3_REGION")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
log = logging.getLogger(__name__)


class StorageHelper:
    def __init__(self):
        self.s3 = boto3.client(
            "s3",
            aws_access_key_id=ACCESS_KEY,
            aws_secret_access_key=SECRET_KEY,
            region_name=REGION_NAME
        )
        log.info("S3 Client Initialized")

    def upload(self, file, path):
        """Upload file lên S3"""
        log.info(f"Uploading to {path}")
        try:
            if hasattr(file, "file"):  # FastAPI UploadFile
                file_obj = file.file
            else:  # đã là file-like (open local file)
                file_obj = file
            self.s3.upload_fileobj(file_obj, BUCKET_NAME, path)
            log.info("Upload successfully!")
            return path
        except ClientError as e:
            log.error("Upload error: {}".format(e))
            raise e

    def download(self, path):
        """Download file từ S3"""
        path = path.strip("/")
        try:
            response = self.s3.get_object(Bucket=BUCKET_NAME, Key=path)
            return response["Body"]
        except ClientError as e:
            log.error("Download error: {}".format(e))

    def copy(self, source_path, dest_path):
        """Copy file trong S3"""
        try:
            copy_source = {"Bucket": BUCKET_NAME, "Key": source_path}
            self.s3.copy(copy_source, BUCKET_NAME, dest_path)
            return dest_path
        except ClientError as e:
            log.error("Copy error: {}".format(e))

    def remove(self, path):
        """Xóa file trong S3"""
        try:
            self.s3.delete_object(Bucket=BUCKET_NAME, Key=path)
            return True
        except ClientError as e:
            log.error("Remove error: {}".format(e))

    def list_files(self, prefix=""):
        """Lấy danh sách file trong bucket"""
        try:
            response = self.s3.list_objects_v2(Bucket=BUCKET_NAME, Prefix=prefix)
            if "Contents" in response:
                files = [obj["Key"] for obj in response["Contents"]]
                return files
            else:
                return []
        except ClientError as e:
            log.error("Get list files error: {}".format(e))
            return []
