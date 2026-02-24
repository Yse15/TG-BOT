"""
handlers.py — обработка входящих сообщений.
Ищет телефонные номера и закрепляет сообщения.
"""

import re
import logging
from aiogram import Router, F
from aiogram.types import Message
from aiogram.exceptions import TelegramAPIError

from storage import save_numbers

logger = logging.getLogger(__name__)

router = Router()

# Регулярное выражение для поиска телефонных номеров.
# Распознаёт форматы: 9112518094, +79112518094, 89112518094
PHONE_PATTERN = re.compile(
    r'(?<!\d)'           # не предшествует цифра
    r'(\+?[78]?\d{10})'  # опциональный префикс + или 7 или 8, затем 10 цифр
    r'(?!\d)',            # не следует цифра
    re.MULTILINE
)


def extract_phones(text: str) -> list[str]:
    """
    Извлекает все телефонные номера из текста.

    :param text: исходный текст сообщения
    :return: список найденных номеров (уникальных)
    """
    matches = PHONE_PATTERN.findall(text)
    # Нормализуем: убираем дубликаты, сохраняем порядок
    seen = set()
    unique = []
    for m in matches:
        if m not in seen:
            seen.add(m)
            unique.append(m)
    return unique


@router.message(F.text)
async def handle_message(message: Message):
    """
    Обработчик всех текстовых сообщений в группе.
    Если найден хотя бы один номер — закрепляет сообщение и сохраняет данные.
    """
    if not message.text:
        return

    phones = extract_phones(message.text)

    if not phones:
        return  # Номеров нет — ничего не делаем

    logger.info(
        f"Обнаружены номера {phones} в чате {message.chat.id}, "
        f"сообщение {message.message_id}."
    )

    # Сохраняем номера в базу данных
    save_numbers(phones, message.chat.id, message.message_id)

    # Закрепляем сообщение (без уведомления)
    try:
        await message.bot.pin_chat_message(
            chat_id=message.chat.id,
            message_id=message.message_id,
            disable_notification=True
        )
        logger.info(
            f"Сообщение {message.message_id} закреплено в чате {message.chat.id}."
        )
    except TelegramAPIError as e:
        # Бот не падает — просто логируем ошибку
        logger.error(
            f"Не удалось закрепить сообщение {message.message_id} "
            f"в чате {message.chat.id}: {e}"
        )
