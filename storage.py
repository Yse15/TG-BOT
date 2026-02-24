"""
storage.py — работа с базой данных SQLite.
Хранит найденные номера телефонов с метаданными.
"""

import sqlite3
import logging
from datetime import datetime, timezone
from config import DB_PATH

logger = logging.getLogger(__name__)


def init_db():
    """Инициализация базы данных: создание таблицы при первом запуске."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS phone_numbers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                phone TEXT NOT NULL,
                chat_id INTEGER NOT NULL,
                message_id INTEGER NOT NULL,
                added_at TEXT NOT NULL,
                reported INTEGER DEFAULT 0
            )
        """)
        conn.commit()
    logger.info("База данных инициализирована.")


def save_numbers(phone_list: list[str], chat_id: int, message_id: int):
    """
    Сохраняет список номеров телефонов в базу данных.

    :param phone_list: список номеров, найденных в сообщении
    :param chat_id: ID чата
    :param message_id: ID сообщения
    """
    now = datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(DB_PATH) as conn:
        for phone in phone_list:
            conn.execute(
                "INSERT INTO phone_numbers (phone, chat_id, message_id, added_at) VALUES (?, ?, ?, ?)",
                (phone, chat_id, message_id, now)
            )
        conn.commit()
    logger.info(f"Сохранены номера {phone_list} из чата {chat_id}, сообщение {message_id}.")


def get_unreported_numbers(chat_id: int) -> list[dict]:
    """
    Возвращает все ещё не попавшие в сводку номера для данного чата.

    :param chat_id: ID чата
    :return: список словарей с полями phone, added_at
    """
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT id, phone, added_at FROM phone_numbers WHERE chat_id = ? AND reported = 0",
            (chat_id,)
        ).fetchall()
    return [dict(row) for row in rows]


def mark_as_reported(ids: list[int]):
    """
    Помечает записи как включённые в сводку.

    :param ids: список ID записей
    """
    if not ids:
        return
    placeholders = ",".join("?" * len(ids))
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            f"UPDATE phone_numbers SET reported = 1 WHERE id IN ({placeholders})",
            ids
        )
        conn.commit()
    logger.info(f"Записи {ids} помечены как отправленные в сводке.")


def get_all_chat_ids() -> list[int]:
    """
    Возвращает список уникальных chat_id, для которых есть неотправленные номера.
    Используется планировщиком для рассылки сводок.
    """
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT DISTINCT chat_id FROM phone_numbers WHERE reported = 0"
        ).fetchall()
    return [row[0] for row in rows]
