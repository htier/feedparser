from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from sqlalchemy import select, delete

from bot.database import async_session, Note

router = Router()

NOTE_KEYWORDS = ["заметка", "запомни", "сохрани", "запиши", "заметить"]


def is_note(text: str) -> bool:
    text_lower = text.lower()
    return any(kw in text_lower for kw in NOTE_KEYWORDS)


async def process_note(message: Message) -> bool:
    """Обрабатывает текст как заметку."""
    text = message.text
    text_lower = text.lower()

    # Убираем ключевое слово из начала
    note_text = text
    for kw in NOTE_KEYWORDS:
        if text_lower.startswith(kw):
            note_text = text[len(kw):].lstrip(":— ").strip()
            break

    if not note_text:
        await message.answer("📝 Напиши текст заметки после слова 'заметка:'")
        return True

    async with async_session() as session:
        note = Note(user_id=message.from_user.id, text=note_text)
        session.add(note)
        await session.commit()

    await message.answer(
        f"📝 *Заметка сохранена!*\n\n_{note_text}_",
        parse_mode="Markdown",
    )
    return True


@router.message(Command("notes"))
async def cmd_notes(message: Message):
    async with async_session() as session:
        result = await session.execute(
            select(Note)
            .where(Note.user_id == message.from_user.id)
            .order_by(Note.created_at.desc())
            .limit(20)
        )
        notes = result.scalars().all()

    if not notes:
        await message.answer("📭 У тебя нет заметок.\n\nНапиши: _заметка: твой текст_", parse_mode="Markdown")
        return

    lines = [f"📝 *Твои заметки* ({len(notes)} шт.):\n"]
    for i, note in enumerate(notes, 1):
        date_str = note.created_at.strftime("%d.%m")
        preview = note.text[:80] + ("..." if len(note.text) > 80 else "")
        lines.append(f"{i}. [{date_str}] {preview}")

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text=f"❌ Удалить: {note.text[:25]}...",
            callback_data=f"del_note:{note.id}"
        )]
        for note in notes[:5]  # Показываем кнопки удаления для последних 5
    ])

    await message.answer("\n".join(lines), parse_mode="Markdown", reply_markup=keyboard)


@router.callback_query(F.data.startswith("del_note:"))
async def delete_note(callback: CallbackQuery):
    note_id = int(callback.data.split(":")[1])

    async with async_session() as session:
        note = await session.get(Note, note_id)
        if note and note.user_id == callback.from_user.id:
            await session.delete(note)
            await session.commit()
            await callback.answer("✅ Заметка удалена!")
            await callback.message.delete()
        else:
            await callback.answer("❌ Заметка не найдена")
