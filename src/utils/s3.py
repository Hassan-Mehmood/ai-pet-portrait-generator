import boto3
import logging
from botocore.exceptions import ClientError
from io import BytesIO
import uuid
import mimetypes
from urllib.parse import quote
from src.config import settings


class S3Client:
    def __init__(self, bucket_name, region_name=None):
        self.s3_client = boto3.client("s3", region_name=region_name)
        self.bucket_name = bucket_name

    def upload_bytes(self, data: bytes, object_name: str, content_type=None):
        try:
            unique_file_name = f"{uuid.uuid4()}.{object_name.split('.')[-1]}"

            # Auto-detect content type from file extension if not provided
            if content_type is None:
                content_type, _ = mimetypes.guess_type(unique_file_name)
                if content_type is None:
                    content_type = "application/octet-stream"

            self.s3_client.upload_fileobj(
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
        except ClientError as e:
            logging.error(e)
            return {"status": "error", "error": str(e)}

    def download_file(self, object_name, file_name):
        try:
            self.s3_client.download_file(self.bucket_name, object_name, file_name)
            return True
        except ClientError as e:
            logging.error(e)
            return False

    def generate_presigned_url(self, client_method, method_parameters, expires_in):
        """
        Generate a presigned Amazon S3 URL that can be used to perform an action.

        :param client_method: The name of the client method that the URL performs.
            Example: "get_object" -> to get an object from S3
            Example: "put_object" -> to put an object in S3
        :param method_parameters: The parameters of the specified client method.
            Example: {"Bucket": self.bucket_name, "Key": object_name}
        :param expires_in: The number of seconds the presigned URL is valid for.
            Example: 3600 -> 1 hour
        :return: The presigned URL.
        """
        try:
            url = self.s3_client.generate_presigned_url(
                ClientMethod=client_method,
                Params=method_parameters,
                ExpiresIn=expires_in,
            )
        except ClientError:
            print(f"Couldn't get a presigned URL for client method '{client_method}'.")
            raise
        return url


s3_client = S3Client(settings.S3_BUCKET_NAME)
