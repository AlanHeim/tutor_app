import sqlite3

# Словарь миграций: ключ — номер версии, значение — список SQL-команд
MIGRATIONS: dict[int, list[str]] = {
    1: [
        """
        CREATE TABLE students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            default_rate REAL NOT NULL,
            default_duration INTEGER NOT NULL DEFAULT 60,
            balance REAL NOT NULL DEFAULT 0.0,
            contact TEXT,
            notes TEXT,
            is_active INTEGER NOT NULL DEFAULT 1
        );
        """,
        """
        CREATE TABLE lessons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            date_time TEXT NOT NULL,
            duration INTEGER NOT NULL DEFAULT 60,
            price REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'planned',
            topic TEXT,
            FOREIGN KEY (student_id) REFERENCES students (id) ON DELETE RESTRICT
        );
        """,
        """
        CREATE TABLE payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            date TEXT NOT NULL,
            comment TEXT,
            FOREIGN KEY (student_id) REFERENCES students (id) ON DELETE RESTRICT
        );
        """,
        "CREATE INDEX idx_lessons_date ON lessons(date_time);",
        "CREATE INDEX idx_lessons_student ON lessons(student_id);",
        "CREATE INDEX idx_payments_student ON payments(student_id);"
    ]
    # Пример будущей миграции №2 (раскомментируете, когда понадобится):
    # 2: [
    #     "ALTER TABLE students ADD COLUMN timezone TEXT DEFAULT 'Europe/Moscow';"
    # ]
}





def apply_migrations(conn: sqlite3.Connection) -> None:
    """Проверяет текущую версию БД и накатывает недостающие миграции."""
    cursor = conn.cursor()

    # Узнаем текущую версию базы
    cursor.execute("PRAGMA user_version;")
    current_version = cursor.fetchone()[0]

    # Сортируем версии по возрастанию и применяем только новые
    for version in sorted(MIGRATIONS.keys()):
        if version > current_version:
            try:
                # Начинаем транзакцию для каждой миграции
                with conn:
                    for sql_statement in MIGRATIONS[version]:
                        conn.execute(sql_statement)
                    # Обновляем версию БД (PRAGMA не поддерживает плейсхолдеры ?, поэтому f-строка безопасна для int)
                    conn.execute(f"PRAGMA user_version = {int(version)};")
                print(f"[DB] Успешно применена миграция v{version}")
            except sqlite3.Error as e:
                print(f"[DB ERROR] Ошибка при миграции на v{version}: {e}")
                raise
