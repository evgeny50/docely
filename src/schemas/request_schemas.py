import uuid

from pydantic import BaseModel
from six import BytesIO


class CreateUser(BaseModel):
    external_id: int


class CreateProject(BaseModel):
    user_id: int
    name: str


class FileUploadRequest(BaseModel):
    file_name: str
    file_size: int
    file_type: str
