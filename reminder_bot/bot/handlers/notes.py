"""Хендлеры для заметок."""

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from loguru import logger

from bot.db.database import get_session
from bot.keyboards.inline import notes_list_keyboard, back_keyboard, main_menu_keyboard
from bot.services import (
    create_note,
    get_user_notes,
    delete_note,
    get_or_create_user,
)
from bot.services.parser import extract_note_content
from bot.utils.helpers import format_notes_list
from bot.config import Config

router = Router()


async def _get_user(session, tg_user, config: Config):
    return await get_or_create_user(
        session=session,
        user_id=tg_user.id,
        first_name=tg_user.first_name,
        username=tg_user.username,
        default_tz=config.default_timezone,
    )


@router.message(Command("notes"))
async def cmd_notes(message: Message, config: Config) -> None:
    async with get_session() as session:
        user = await _get_user(session, message.from_user, config)
        notes = await get_user_notes(session, user.id)

    text = "<b>📝 Твои заметки:</b>\n\n" + format_notes_list(notes)
    kb = notes_list_keyboard(notes) if notes else back_keyboard()
    await message.answer(text, parse_mode="HTML", reply_markup=kb)


@router.callback_query(lambda c: c.data == "my_notes")
async def cb_my_notes(callback: CallbackQuery, config: Config) -> None:
    async with get_session() as session:
        user = await _get_user(session, callback.from_user, config)
        notes = await get_user_notes(session, user.id)

    text = "<b>📝 Твои заметки:</b>\n\n" + format_notes_list(notes)
    kb = notes_list_keyboard(notes) if notes else back_keyboard()
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=kb)
    await callback.answer()


async def handle_note_text(message: Message, config: Config) -> None:
    """Создаёт заметку из текстового сообщения."""
    content = extract_note_content(message.text)

    async with get_session() as session:
        user = await _get_user(session, message.from_user, config)
        note = await create_note(
            session=session,
            user_id=user.id,
            content=content,
        )

    await message.answer(
        f"📝 <b>Заметка сохранена!</b>\n\n{note.content}",
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(),
    )
    logger.info(f"Note {note.id} created for user {user.id}")


@router.callback_query(lambda c: c.data and c.data.startswith("del_note:"))
async def cb_delete_note(callback: CallbackQuery, config: Config) -> None:
    note_id = int(callback.data.split(":")[1])
    async with get_session() as session:
        user = await _get_user(session, callback.from_user, config)
        deleted = await delete_note(session, note_id, user.id)
        notes = await get_user_notes(session, user.id)

    if deleted:
        text = "<b>📝 Твои заметки:</b>\n\n" + format_notes_list(notes)
        kb = notes_list_keyboard(notes) if notes else back_keyboard()
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=kb)
        await callback.answer("Заметка удалена!")
    else:
        await callback.answer("Заметка не найдена", show_alert=True)
