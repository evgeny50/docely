import os
import uuid
from typing import BinaryIO

from boto3 import client
from dotenv import load_dotenv

from exceptions.file import FileExtensionError

load_dotenv()
from schemas.request_schemas import FileUploadRequest

s3_client = client(
    "s3",
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
    endpoint_url=os.getenv("AWS_ENDPOINT_URL_S3"),
    region_name=os.getenv("AWS_REGION"),
)

BUCKET_NAME=os.getenv("BUCKET_NAME")
async def check_extension(file_extension: str) -> bool:
    if file_extension in ["txt", "pdf"]:
        return True


async def upload_file_to_s3(project_id: str, file: FileUploadRequest, body: BinaryIO):
    file_extension = file.file_name.split(".")[-1] if "." in file.file_name else ""
    access_extension = await check_extension(file_extension)
    if not access_extension:
        raise FileExtensionError()
    unique_id = uuid.uuid4()
    s3_key = f"projects/{project_id}/documents/{unique_id}.{file_extension}"

    presigned_url = s3_client.put_object(
        Bucket=BUCKET_NAME,
        Key=s3_key,
        Body=body,
        ContentType=file.file_type,
    )

    return {
        "data": {
            "upload_url": presigned_url,
            "s3_key": s3_key,
        }
    }
