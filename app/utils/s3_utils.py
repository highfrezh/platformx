import boto3
from botocore.exceptions import ClientError
from app.core.config import settings
import uuid
import logging

logger = logging.getLogger(__name__)

class S3Service:
    def __init__(self):
        self.bucket = settings.S3_BUCKET
        self.client = None
        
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

    def upload_file(self, file_content, filename, content_type):
        if not self.client:
            raise Exception("S3 client not configured")
            
        # Generate a unique filename to prevent collisions
        ext = filename.split('.')[-1]
        unique_filename = f"receipts/{uuid.uuid4()}.{ext}"
        
        try:
            self.client.put_object(
                Bucket=self.bucket,
                Key=unique_filename,
                Body=file_content,
                ContentType=content_type,
                ACL='public-read' # Assuming public bucket, R2/S3 usually support this or policies
            )
            
            # Construct public URL
            if settings.S3_ENDPOINT_URL:
                url = f"{settings.S3_ENDPOINT_URL}/{self.bucket}/{unique_filename}"
            else:
                url = f"https://{self.bucket}.s3.{settings.S3_REGION}.amazonaws.com/{unique_filename}"
                
            return url
        except ClientError as e:
            logger.error(f"S3 Upload Error: {e}")
            raise Exception(f"Failed to upload file to storage: {str(e)}")

s3_service = S3Service()
