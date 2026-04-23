from fastapi import FastAPI
from sqlalchemy import insert, select
from starlette.responses import JSONResponse

from src.exceptions.api import UserNotFound
from src.core.db.models import User, Project
from src.schemas.request_schemas import CreateProject, CreateUser
from src.schemas.response_schemas import CreateProjectResponse, CreateUserResponse
from src.sql_alchemy.database import get_db_async_context_manager

app = FastAPI(
    title="Awesome app"
)

@app.get("/health")
async def health() -> JSONResponse:
    return JSONResponse(
        content={"health": "ok"}
    )


@app.post("/user/create")
async def create_user(user: CreateUser) -> CreateUserResponse:
    async with get_db_async_context_manager() as db_session:
        statement = insert(User).values(user.model_dump()).returning(User)
        result = await db_session.execute(statement)
        created_user = result.scalar_one()
        return CreateUserResponse(user_uuid=created_user.id)


@app.post("/project/create")
async def create_project(project: CreateProject) -> CreateProjectResponse:
    async with get_db_async_context_manager() as db_session:
        query = select(User.id).where(User.external_id == project.user_id)
        user_uuid = await db_session.scalar(query)
        stmt = (
            insert(Project)
            .values(name=project.name, user_id=user_uuid)
            .returning(Project)
        )
        result = await db_session.execute(stmt)
        created_project = result.scalar_one()
        return CreateProjectResponse(id_=created_project.id, name=created_project.name)
