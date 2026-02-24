"""
scheduler.py — логика 8-часовой сводки.
Периодически отправляет в группы сообщение со списком новых номеров.
"""

import asyncio
import logging
from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from storage import get_all_chat_ids, get_unreported_numbers, mark_as_reported
from config import SUMMARY_INTERVAL_SECONDS

logger = logging.getLogger(__name__)


async def send_summary(bot: Bot, chat_id: int):
    """
    Формирует и отправляет сводку новых номеров для одного чата.
    После успешной отправки помечает номера как включённые в сводку.

    :param bot: экземпляр Telegram Bot
    :param chat_id: ID чата
    """
    records = get_unreported_numbers(chat_id)

    if not records:
        # Нет новых номеров — сводку не отправляем
        logger.info(f"Чат {chat_id}: нет новых номеров для сводки.")
        return

    # Формируем текст сводки
    phones_text = "\n".join(f"• {r['phone']}" for r in records)
    text = (
        "📋 <b>Сводка телефонных номеров за последние 8 часов:</b>\n\n"
        f"{phones_text}"
    )

    logger.info(f"Отправка сводки в чат {chat_id}: {len(records)} номеров.")

    try:
        sent = await bot.send_message(
            chat_id=chat_id,
            text=text,
            parse_mode="HTML"
        )

        # Закрепляем сводку (без уведомления)
        await bot.pin_chat_message(
            chat_id=chat_id,
            message_id=sent.message_id,
            disable_notification=True
        )
        logger.info(f"Сводка закреплена в чате {chat_id}.")

        # Помечаем номера как вошедшие в сводку
        ids = [r["id"] for r in records]
        mark_as_reported(ids)

    except TelegramAPIError as e:
        logger.error(f"Ошибка при отправке сводки в чат {chat_id}: {e}")


async def scheduler_loop(bot: Bot):
    """
    Основной цикл планировщика.
    Каждые SUMMARY_INTERVAL_SECONDS секунд отправляет сводку во все чаты,
    где накопились новые номера.
    """
    logger.info(
        f"Планировщик запущен. Интервал сводки: "
        f"{SUMMARY_INTERVAL_SECONDS // 3600} ч."
    )
    while True:
        await asyncio.sleep(SUMMARY_INTERVAL_SECONDS)

        chat_ids = get_all_chat_ids()
        logger.info(f"Запуск плановой сводки. Активных чатов: {len(chat_ids)}.")

        for chat_id in chat_ids:
            await send_summary(bot, chat_id)
