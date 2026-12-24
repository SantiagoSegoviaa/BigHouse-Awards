import boto3
import asyncio
from botocore.config import Config

from bighouse_api.config import settings

BUCKET = settings.r2_bucket_name

_client = boto3.client(
    "s3",
    endpoint_url=settings.r2_bucket_endpoint,
    aws_access_key_id=settings.r2_access_key_id,
    aws_secret_access_key=settings.r2_secret_access_key,
    region_name="auto",
    config=Config(signature_version="s3v4"),
)


def sign_put(key: str, content_type: str, expires_in: int = 300) -> str:
    """Genera una URL firmada para subir un archivo a R2."""
    return _client.generate_presigned_url(
        "put_object",
        Params={"Bucket": BUCKET, "Key": key, "ContentType": content_type},
        ExpiresIn=expires_in
    )

async def delete(key: str) -> None:
    """Borra un archivo. Si no existe, no hace nada."""
    await asyncio.to_thread(_client.delete_object, Bucket=BUCKET, Key=key)

async def upload(key: str, data: bytes, content_type: str) -> None:
    """Sube bytes que están en memoria."""
    await asyncio.to_thread(
        _client.put_object,
        Bucket=BUCKET,
        Key=key,
        Body=data,
        ContentType=content_type,
    )

def sign_get(key: str, expires_in: int = 3600) -> str:

    return _client.generate_presigned_url(
        "get_object",
        Params={"Bucket": BUCKET, "Key": key},
        ExpiresIn=expires_in
    )