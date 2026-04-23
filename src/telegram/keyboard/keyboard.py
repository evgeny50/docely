from __future__ import annotations

import uuid

from aiogram import F, Dispatcher
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from core.db.models import Project
dp = Dispatcher()



async def main_keyboard(message: Message) -> None:
    builder = InlineKeyboardBuilder()
    builder.button(text=f"Создать проект", callback_data="create_project")
    builder.button(text=f"Удалить проект", callback_data="delete_project")
    builder.button(text=f"Выбрать проект", callback_data="select_project")
    builder.adjust(2, 2)
    await message.answer("Выберете действие", reply_markup=builder.as_markup())


async def select_project_keyboard(callback: CallbackQuery, projects: list[Project]) -> None:
    builder = InlineKeyboardBuilder()
    builder.button(text="Назад", callback_data="back_to_menu")
    for project in projects:
        builder.button(text=project.name, callback_data=f"select_project:{project.id}")
    builder.adjust(2, 2)
    await callback.message.answer("Выберете проект", reply_markup=builder.as_markup())


async def project_options(callback: CallbackQuery, project_id: str) -> None:
    builder = InlineKeyboardBuilder()

    builder.button(text="Назад", callback_data="back_to_menu")
    builder.button(text="Просмотреть файлы проекта", callback_data=f"view_files:{project_id}")
    builder.button(text="Загрузить файлы", callback_data=f"upload_file:{project_id}")
    builder.button(text="Удалить файлы", callback_data=f"delete_files:{project_id}")
    builder.button(text="Перейти в чат", callback_data=f"chat:{project_id}")

    builder.adjust(2, 2)
    await callback.message.answer("Выберете действие", reply_markup=builder.as_markup())


async def exit_chat(message: Message) -> None:
    builder = InlineKeyboardBuilder()

    builder.button(text="Завершить", callback_data="exit_chat")

    builder.adjust(1, 1)
    # await message.answer("Выйти из чата?", reply_markup=builder.as_markup())




