import sqlite3
from pathlib import Path
from typing import Union

from database.migrations import apply_migrations


def create_connection(db_path: Union[Path, str]) -> sqlite3.Connection:
    """
    Создает подключение к SQLite, включает внешние ключи
    и автоматически применяет все новые миграции.
    """
    # str(db_path) нужен для совместимости с pathlib.Path и ":memory:"
    conn = sqlite3.connect(str(db_path))

    # Позволяет обращаться к колонкам не только по индексу row[0], но и по имени row["name"]
    conn.row_factory = sqlite3.Row

    # В SQLite внешние ключи выключены по умолчанию — включаем принудительно
    conn.execute("PRAGMA foreign_keys = ON;")

    # Накатываем миграции при старте
    apply_migrations(conn)

    return conn

