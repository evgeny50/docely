import asyncio
import os
from pathlib import Path

from aiogram import Dispatcher, Bot, html, F
from aiogram.client.default import DefaultBotProperties
from aiogram.dispatcher import router
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import Message, CallbackQuery
from dotenv import load_dotenv
from sqlalchemy import insert, select, delete
from sqlalchemy.exc import IntegrityError
from aiogram.types import FSInputFile

from core.db.models import User, Project
from core.storage.s3 import s3_client, upload_file_to_s3
from exceptions.file import FileExtensionError
from schemas.request_schemas import FileUploadRequest
from sql_alchemy.database import get_db_async_context_manager
from telegram.keyboard.keyboard import main_keyboard, select_project_keyboard, project_options, exit_chat
load_dotenv()


TOKEN = os.getenv("TG_TOKEN")
dp = Dispatcher()

BACK_TARGETS = {
    "main_menu": main_keyboard,
    "select_project": select_project_keyboard,
}


@dp.callback_query(F.data == "back_to_menu")
async def add_back_button(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    # await state.clear()

    data = await state.get_data()
    target = data.get("back_target")
    handler = BACK_TARGETS.get(target)
    if handler:
        await handler(message=callback.message)


class ProjectStatesCreate(StatesGroup):
    name = State()


class ProjectStatesDelete(StatesGroup):
    name = State()


class FileUploadState(StatesGroup):
    waiting_file = State()
    project_name = State()


class ProjectStatesSelect(StatesGroup):
    back_target = State()
    projects = State()


class ChatState(StatesGroup):
    waiting_question = State()


@dp.callback_query(F.data == "create_project")
async def ask_project_name_for_create(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await callback.message.answer("Введите название проекта:")
    await state.set_state(ProjectStatesCreate.name)


@dp.callback_query(F.data == "delete_project")
async def ask_project_name_for_delete(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await callback.message.answer("Введите название проекта:")
    await state.set_state(ProjectStatesDelete.name)


@dp.callback_query(F.data == "select_project")
async def get_user_id_for_select(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await callback.message.answer("Ваши проекты")
    async with get_db_async_context_manager() as db_session:
        statement = select(Project).join(User, Project.user_id == User.id).where(
            User.external_id == callback.from_user.id)
        result = await db_session.execute(statement)
        projects = result.scalars().all()
    await state.set_state(ProjectStatesSelect.back_target)
    await state.set_state(ProjectStatesSelect.projects)
    await state.update_data(back_target="main_menu")
    await state.update_data(projects=projects)
    await select_project_keyboard(callback=callback, projects=projects)


@dp.message(ProjectStatesCreate.name)
async def create_project(message: Message, state: FSMContext) -> None:
    async with get_db_async_context_manager() as db_session:
        query = select(User.id).where(User.external_id == message.from_user.id)
        user_uuid = await db_session.scalar(query)
        stmt = insert(Project).values(name=message.text, user_id=user_uuid)
        try:
            await db_session.execute(stmt)
        except IntegrityError:
            await message.answer("Проект с таким именем уже существует")
        else:
            await message.answer("Проект успешно создан")
            await state.clear()
    await main_keyboard(message=message)


@dp.message(ProjectStatesDelete.name)
async def delete_project(message: Message, state: FSMContext) -> None:
    async with get_db_async_context_manager() as db_session:
        query = select(User.id).where(User.external_id == message.from_user.id)
        user_uuid = await db_session.scalar(query)
        stmt = delete(Project).where(Project.name == message.text, Project.user_id == user_uuid)
        await db_session.execute(stmt)
        await message.answer("Проект успешно удален")
        await state.clear()
    await main_keyboard(message=message)


@dp.callback_query(F.data.startswith("select_project:"))
async def select_project(callback: CallbackQuery, state: FSMContext) -> None:
    project_id = callback.data.split(":")[1]
    async with get_db_async_context_manager() as db_session:
        query = select(Project.name).where(Project.id == project_id)
        project_name = await db_session.scalar(query)
    await callback.message.answer(f"Выбран проект {project_name}")
    await state.update_data(project_name=project_name)
    await project_options(callback=callback, project_id=project_id)


@dp.message(FileUploadState.waiting_file, F.document)
async def load_file(message: Message, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()

    document = message.document
    file = await bot.get_file(document.file_id)

    await message.answer(
        f"Файл получен: {document.file_name}\n"
        f"project_id: {await state.get_value('project_name')}\n"
        f"type: {document.mime_type}"
    )
    project_name = data.get("data")
    project_id = data.get("project_id")
    try:
        await upload_file_to_s3(project_id=project_id, file=FileUploadRequest(
            file_name=document.file_name,
            file_size=document.file_size,
            file_type=document.mime_type,
        ),
            body=await bot.download_file(file.file_path))
    except FileExtensionError:
        await message.answer("Данный тип файлов не поддерживается")
    else:
        await message.answer("Файл успешно загружен")
    await state.clear()
    await state.update_data(project_name=project_name, project_id=project_id)
    # await project_options(callback=callback, project_id=project_id)


@dp.callback_query(F.data.startswith("upload_file:"))
async def upload_file(callback: CallbackQuery, state: FSMContext) -> None:
    project_id = callback.data.split(":")[1]
    await state.update_data(project_id=project_id)
    await state.set_state(FileUploadState.waiting_file)

    await callback.answer()
    await callback.message.answer("Отправьте файл документом")


@dp.callback_query(F.data.startswith("chat:"))
async def chat(callback: CallbackQuery, state: FSMContext):
    project_id = callback.data.split(":")[1]

    await state.update_data(project_id=project_id)
    await state.set_state(ChatState.waiting_question)

    await callback.answer()
    await callback.message.answer("Введите вопрос")


@dp.message(ChatState.waiting_question)
async def get_question(message: Message, state: FSMContext) -> None:
    data = await state.get_data()

    question = message.text
    await exit_chat(message=message)


async def create_user(message: Message) -> None:
    async with get_db_async_context_manager() as db_session:
        statement = insert(User).values(
            username=message.from_user.username,
            name=message.from_user.first_name,
            external_id=message.chat.id,
        )
        try:
            await db_session.execute(statement)
        except IntegrityError:
            pass


@dp.message(CommandStart())
async def command_start_handler(message: Message) -> None:
    await create_user(message=message)
    await message.answer(f"Привет, {html.bold(message.from_user.full_name)}!")
    await main_keyboard(message=message)


async def main() -> None:
    # Initialize Bot instance with default bot properties which will be passed to all API calls
    bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))

    # And the run events dispatching
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
