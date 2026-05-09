import os
try:
    import boto3
    from botocore.exceptions import ClientError
except ImportError:
    boto3 = None
    ClientError = Exception
from app.core.config import settings
import uuid
import logging

logger = logging.getLogger(__name__)

class StorageService:
    def __init__(self):
        self.storage_type = settings.STORAGE_TYPE
        self.bucket = settings.S3_BUCKET
        self.client = None
        
        if self.storage_type == "s3":
            if not boto3:
                raise Exception("boto3 is not installed. Run 'pip install boto3' to use S3 storage.")
            if settings.S3_ACCESS_KEY and settings.S3_SECRET_KEY:
                self.client = boto3.client(
                    's3',
                    aws_access_key_id=settings.S3_ACCESS_KEY,
                    aws_secret_access_key=settings.S3_SECRET_KEY,
                    endpoint_url=settings.S3_ENDPOINT_URL,
                    region_name=settings.S3_REGION
                )
            else:
                logger.warning("S3 credentials not fully configured. Uploads will fail.")
        else:
            # Ensure local directory exists
            if not os.path.exists(settings.LOCAL_STORAGE_PATH):
                os.makedirs(settings.LOCAL_STORAGE_PATH)

    def upload_file(self, file_content, filename, content_type):
        ext = filename.split('.')[-1]
        unique_filename = f"{uuid.uuid4()}.{ext}"
        
        if self.storage_type == "s3":
            return self._upload_to_s3(file_content, unique_filename, content_type)
        else:
            return self._upload_to_local(file_content, unique_filename)

    def _upload_to_s3(self, file_content, unique_filename, content_type):
        if not self.client:
            raise Exception("S3 client not configured")
            
        key = f"receipts/{unique_filename}"
        try:
            self.client.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=file_content,
                ContentType=content_type,
                ACL='public-read'
            )
            
            if settings.S3_ENDPOINT_URL:
                url = f"{settings.S3_ENDPOINT_URL}/{self.bucket}/{key}"
            else:
                url = f"https://{self.bucket}.s3.{settings.S3_REGION}.amazonaws.com/{key}"
                
            return url
        except ClientError as e:
            logger.error(f"S3 Upload Error: {e}")
            raise Exception(f"Failed to upload file to storage: {str(e)}")

    def _upload_to_local(self, file_content, unique_filename):
        file_path = os.path.join(settings.LOCAL_STORAGE_PATH, unique_filename)
        try:
            with open(file_path, "wb") as f:
                f.write(file_content)
            
            # Return local access URL
            return f"{settings.BASE_URL}/{settings.LOCAL_STORAGE_PATH}/{unique_filename}"
        except Exception as e:
            logger.error(f"Local Upload Error: {e}")
            raise Exception(f"Failed to save file locally: {str(e)}")

storage_service = StorageService()
# Keep s3_service alias for compatibility with existing code
s3_service = storage_service
