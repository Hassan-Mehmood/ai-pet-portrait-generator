"""
Async S3 client using aioboto3 for true non-blocking S3 operations.

Installation required: pip install aioboto3
"""

import aioboto3
import logging
from io import BytesIO
import uuid
import mimetypes
from urllib.parse import quote
from src.config import settings


class AsyncS3Client:
    def __init__(self, bucket_name, region_name=None):
        self.session = aioboto3.Session()
        self.bucket_name = bucket_name
        self.region_name = region_name

    async def upload_bytes(self, data: bytes, object_name: str, content_type=None):
        """
        Upload bytes to S3 asynchronously.

        Args:
            data: Bytes to upload
            object_name: Base name for the object (will be made unique)
            content_type: Optional content type (auto-detected if not provided)

        Returns:
            dict: {"status": "success", "url": "..."} or {"status": "error", "error": "..."}
        """
        try:
            unique_file_name = f"{uuid.uuid4()}.{object_name.split('.')[-1]}"

            # Auto-detect content type from file extension if not provided
            if content_type is None:
                content_type, _ = mimetypes.guess_type(unique_file_name)
                if content_type is None:
                    content_type = "application/octet-stream"

            async with self.session.client("s3", region_name=self.region_name) as s3:
                await s3.upload_fileobj(
                    BytesIO(data),
                    self.bucket_name,
                    unique_file_name,
                    ExtraArgs={
                        "ContentType": content_type,
                        "ContentDisposition": "inline",  # Force preview in browser
                    },
                )

            # URL encode the filename to handle special characters
            encoded_filename = quote(unique_file_name, safe="")
            return {
                "status": "success",
                "url": f"https://{self.bucket_name}.s3.amazonaws.com/{encoded_filename}",
            }
        except Exception as e:
            logging.error(f"S3 upload error: {e}")
            return {"status": "error", "error": str(e)}

    async def download_file(self, object_name, file_name):
        """Download a file from S3 asynchronously."""
        try:
            async with self.session.client("s3", region_name=self.region_name) as s3:
                await s3.download_file(self.bucket_name, object_name, file_name)
            return True
        except Exception as e:
            logging.error(f"S3 download error: {e}")
            return False

    async def generate_presigned_url(self, client_method, method_parameters, expires_in):
        """
        Generate a presigned Amazon S3 URL asynchronously.

        Args:
            client_method: The name of the client method ("get_object", "put_object", etc.)
            method_parameters: The parameters of the specified client method
            expires_in: The number of seconds the presigned URL is valid for

        Returns:
            str: The presigned URL
        """
        try:
            async with self.session.client("s3", region_name=self.region_name) as s3:
                url = await s3.generate_presigned_url(
                    ClientMethod=client_method,
                    Params=method_parameters,
                    ExpiresIn=expires_in,
                )
            return url
        except Exception as e:
            print(f"Couldn't get a presigned URL for client method '{client_method}': {e}")
            raise


# Singleton instance
async_s3_client = AsyncS3Client(settings.S3_BUCKET_NAME)
