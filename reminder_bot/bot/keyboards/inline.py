from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_menu_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="⏰ Мои напоминания", callback_data="my_reminders"),
        InlineKeyboardButton(text="📝 Мои заметки", callback_data="my_notes"),
    )
    builder.row(
        InlineKeyboardButton(text="⚙️ Настройки", callback_data="settings"),
        InlineKeyboardButton(text="❓ Помощь", callback_data="help"),
    )
    return builder.as_markup()


def reminders_list_keyboard(reminders: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for r in reminders:
        short_text = r.text[:30] + "…" if len(r.text) > 30 else r.text
        builder.row(
            InlineKeyboardButton(
                text=f"🗑 {short_text}",
                callback_data=f"del_reminder:{r.id}",
            )
        )
    builder.row(InlineKeyboardButton(text="« Назад", callback_data="back_main"))
    return builder.as_markup()


def notes_list_keyboard(notes: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for note in notes:
        title = note.title or (note.content[:25] + "…" if len(note.content) > 25 else note.content)
        builder.row(
            InlineKeyboardButton(text=f"🗑 {title}", callback_data=f"del_note:{note.id}")
        )
    builder.row(InlineKeyboardButton(text="« Назад", callback_data="back_main"))
    return builder.as_markup()


def reminder_sent_keyboard(reminder_id: int) -> InlineKeyboardMarkup:
    """Клавиатура под сообщением-напоминанием."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Готово", callback_data=f"ack:{reminder_id}"),
        InlineKeyboardButton(text="⏰ Отложить на 10 мин", callback_data=f"snooze:{reminder_id}"),
    )
    return builder.as_markup()


def settings_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🌍 Изменить часовой пояс", callback_data="change_tz")
    )
    builder.row(InlineKeyboardButton(text="« Назад", callback_data="back_main"))
    return builder.as_markup()


def back_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="« Назад", callback_data="back_main"))
    return builder.as_markup()


def confirm_keyboard(action: str, item_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"confirm_{action}:{item_id}"),
        InlineKeyboardButton(text="❌ Отмена", callback_data="back_main"),
    )
    return builder.as_markup()
