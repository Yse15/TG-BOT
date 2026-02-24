"""
main.py — точка входа Telegram-бота.
Запускает бота в режиме polling и планировщик сводок.
"""

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import BOT_TOKEN
from storage import init_db
from handlers import router
from scheduler import scheduler_loop

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


async def main():
    """Главная функция: инициализация БД, запуск бота и планировщика."""

    # Инициализируем базу данных (создаёт файл/таблицы при первом запуске)
    init_db()

    # Создаём экземпляры Bot и Dispatcher
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher()

    # Подключаем роутер с обработчиками сообщений
    dp.include_router(router)

    logger.info("Бот запущен. Ожидание сообщений...")

    # Запускаем планировщик и polling параллельно
    await asyncio.gather(
        dp.start_polling(bot, allowed_updates=["message"]),
        scheduler_loop(bot),
    )


if __name__ == "__main__":
    asyncio.run(main())
