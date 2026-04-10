from aiogram import Router

from bot.handlers import start, reminders, notes, text

def get_router() -> Router:
    router = Router()
    router.include_router(start.router)
    router.include_router(reminders.router)
    router.include_router(notes.router)
    router.include_router(text.router)  # Должен быть последним!
    return router
