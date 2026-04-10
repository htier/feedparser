from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery

from bot.db.database import get_session
from bot.services import get_or_create_user
from bot.keyboards.inline import main_menu_keyboard, settings_keyboard, back_keyboard
from bot.config import Config

router = Router()

HELP_TEXT = """
<b>Как пользоваться ботом:</b>

<b>Напоминания:</b>
• <code>напомни через 10 минут позвонить маме</code>
• <code>разбуди в 7 утра</code>
• <code>напомни завтра в 15:00 встреча</code>
• <code>будильник на 3 ночи спать надо!</code>
• <code>remind me in 2 hours to drink water</code>

<b>Заметки:</b>
• <code>заметка: пароль от wifi 12345</code>
• <code>запомни: купить молоко, яйца</code>
• <code>сохрани: идея для проекта...</code>

<b>Кнопки меню:</b>
• ⏰ <b>Мои напоминания</b> — список активных напоминаний
• 📝 <b>Мои заметки</b> — список заметок
• ⚙️ <b>Настройки</b> — часовой пояс и другие настройки

<b>Просто пиши мне как другу</b> — я пойму! 🤖
"""

WELCOME_TEXT = """
Привет, {name}! 👋

Я <b>умный бот-напоминалка</b>. Вот что я умею:

⏰ Напомнить тебе о чём-то через X минут или в конкретное время
🌙 Поставить будильник (например: "разбуди в 7 утра")
📝 Сохранить заметку
🤖 Понимаю обычный текст — не нужно знать команды!

<b>Попробуй прямо сейчас:</b>
<i>напомни через 5 минут проверить почту</i>
"""


@router.message(CommandStart())
async def cmd_start(message: Message, config: Config) -> None:
    user = message.from_user
    async with get_session() as session:
        await get_or_create_user(
            session=session,
            user_id=user.id,
            first_name=user.first_name,
            username=user.username,
            last_name=user.last_name,
            default_tz=config.default_timezone,
        )

    await message.answer(
        WELCOME_TEXT.format(name=user.first_name),
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(),
    )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP_TEXT, parse_mode="HTML", reply_markup=back_keyboard())


@router.callback_query(lambda c: c.data == "help")
async def cb_help(callback: CallbackQuery) -> None:
    await callback.message.edit_text(HELP_TEXT, parse_mode="HTML", reply_markup=back_keyboard())
    await callback.answer()


@router.callback_query(lambda c: c.data == "back_main")
async def cb_back_main(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "Главное меню 👇",
        reply_markup=main_menu_keyboard(),
    )
    await callback.answer()


@router.callback_query(lambda c: c.data == "settings")
async def cb_settings(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "⚙️ <b>Настройки</b>\n\nВыбери что хочешь изменить:",
        parse_mode="HTML",
        reply_markup=settings_keyboard(),
    )
    await callback.answer()


@router.callback_query(lambda c: c.data == "change_tz")
async def cb_change_tz(callback: CallbackQuery) -> None:
    text = (
        "🌍 <b>Смена часового пояса</b>\n\n"
        "Отправь название своего часового пояса, например:\n"
        "• <code>Europe/Moscow</code> (Москва)\n"
        "• <code>Asia/Tashkent</code> (Ташкент)\n"
        "• <code>Asia/Almaty</code> (Алматы)\n"
        "• <code>Europe/Kiev</code> (Киев)\n"
        "• <code>Asia/Baku</code> (Баку)\n\n"
        "Или напиши /tz Europe/Moscow"
    )
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=back_keyboard())
    await callback.answer()
