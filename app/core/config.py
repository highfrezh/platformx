from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    # Database Configuration
    DATABASE_URL: str

    # JWT Configuration
    SECRET_KEY: str
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int 
    REFRESH_TOKEN_EXPIRE_DAYS: int

    # Storage Configuration
    STORAGE_TYPE: str = "local" # local or s3
    LOCAL_STORAGE_PATH: str = "uploads"
    BASE_URL: str = "http://localhost:8000"

    # S3/R2 Configuration
    S3_BUCKET: Optional[str] = None
    S3_ACCESS_KEY: Optional[str] = None
    S3_SECRET_KEY: Optional[str] = None
    S3_ENDPOINT_URL: Optional[str] = None
    S3_REGION: Optional[str] = "us-east-1"

    # Email Configuration
    EMAIL_PROVIDER: str = "console" # console, resend, sendgrid
    FROM_EMAIL: str = "noreply@platformx.com"
    EMAIL_PROVIDER_API_KEY: Optional[str] = None

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()