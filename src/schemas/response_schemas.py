import uuid

from pydantic_settings import BaseSettings


class CreateProjectResponse(BaseSettings):
    id_: uuid.UUID
    name: str


class CreateUserResponse(BaseSettings):
    user_uuid: uuid.UUID