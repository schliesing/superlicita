from functools import lru_cache
import boto3

from app.config import get_settings


class ObjectStorage:
    def __init__(self) -> None:
        settings = get_settings()
        self.bucket = settings.s3_bucket
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key,
            use_ssl=settings.s3_secure,
        )

    def put_bytes(self, key: str, data: bytes, media_type: str) -> None:
        self.client.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType=media_type)

    def get_bytes(self, key: str) -> bytes:
        response = self.client.get_object(Bucket=self.bucket, Key=key)
        return response["Body"].read()

    def upload_file(self, key: str, path: str, media_type: str) -> None:
        with open(path, "rb") as stream:
            self.client.upload_fileobj(stream, self.bucket, key, ExtraArgs={"ContentType": media_type})


@lru_cache
def get_storage() -> ObjectStorage:
    return ObjectStorage()
