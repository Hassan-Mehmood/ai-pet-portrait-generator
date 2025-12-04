"""
Configuration module for MixtilesImageGenerator API
"""

import os
from dotenv import load_dotenv
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

# Load environment variables
load_dotenv()


class Settings(BaseSettings):
    """Application settings"""

    # Replicate API Configuration
    REPLICATE_API_TOKEN: str = os.getenv("REPLICATE_API_TOKEN")

    # Supabase Configuration
    SUPABASE_URL: str = os.getenv("SUPABASE_URL")
    SUPABASE_KEY: str = os.getenv("SUPABASE_KEY")
    DATABASE_URL: str = os.getenv("DATABASE_URL")

    S3_BUCKET_NAME: str = os.getenv("S3_BUCKET_NAME")
    UPSTASH_REDIS_REST_URL: str
    UPSTASH_REDIS_REST_TOKEN: str

    LAMBDA_FUNCTION_NAME: str
    USE_LAMBDA_ASYNC_INVOCATION: str

    # Shopify Configuration
    ALLOWED_SHOP: str = os.getenv("ALLOWED_SHOP")

    # FastAPI Configuration
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 7999
    API_TITLE: str = "MixtilesImageGenerator API"
    API_DESCRIPTION: str = "API for generating and editing images using Seedream 4.0"
    API_VERSION: str = "1.0.0"

    # File Upload Configuration
    MAX_FILE_SIZE: int = 10485760  # 10MB
    ALLOWED_EXTENSIONS: str = "jpg,jpeg,png,bmp,tiff,webp"  # Comma-separated string
    DAILY_REQ_LIMIT_FOR_FREE_USER: int = 600

    # Logging Configuration
    LOG_LEVEL: str = "INFO"

    # Output Configuration
    OUTPUT_DIR: str = "outputs"

    model_config = SettingsConfigDict(case_sensitive=True, env_file=".env")

    @property
    def allowed_extensions_list(self) -> List[str]:
        """Get ALLOWED_EXTENSIONS as a list"""
        return [ext.strip() for ext in self.ALLOWED_EXTENSIONS.split(",")]


# Create settings instance
settings = Settings()
