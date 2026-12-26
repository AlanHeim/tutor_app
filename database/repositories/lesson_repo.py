import sqlite3
from typing import Optional
from database.models import Lesson


class LessonRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    @staticmethod
    def _row_to_lesson(row: sqlite3.Row) -> Lesson:
        # Проверяем, есть ли колонка student_name в результате запроса (она есть при JOIN)
        student_name = row["student_name"] if "student_name" in row.keys() else None
        return Lesson(
            id=row["id"],
            student_id=row["student_id"],
            date_time=row["date_time"],
            duration=row["duration"],
            price=row["price"],
            status=row["status"],
            topic=row["topic"],
            student_name=student_name,
        )

    def create(self, lesson: Lesson) -> Lesson:
        cursor = self.conn.execute(
            """
            INSERT INTO lessons (student_id, date_time, duration, price, status, topic)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                lesson.student_id,
                lesson.date_time,
                lesson.duration,
                lesson.price,
                lesson.status,
                lesson.topic,
            ),
        )
        self.conn.commit()
        lesson.id = cursor.lastrowid
        return lesson

    def get_by_id(self, lesson_id: int) -> Optional[Lesson]:
        cursor = self.conn.execute(
            """
            SELECT l.*, s.name AS student_name
            FROM lessons l
            LEFT JOIN students s ON l.student_id = s.id
            WHERE l.id = ?
            """,
            (lesson_id,),
        )
        row = cursor.fetchone()
        return self._row_to_lesson(row) if row else None

    def get_by_date_range(self, start_dt: str, end_dt: str) -> list[Lesson]:
        """Возвращает уроки за период (например, за день или за месяц)."""
        cursor = self.conn.execute(
            """
            SELECT l.*, s.name AS student_name
            FROM lessons l
            LEFT JOIN students s ON l.student_id = s.id
            WHERE l.date_time >= ? AND l.date_time <= ?
            ORDER BY l.date_time ASC
            """,
            (start_dt, end_dt),
        )
        return [self._row_to_lesson(row) for row in cursor.fetchall()]

    def get_by_student(self, student_id: int) -> list[Lesson]:
        cursor = self.conn.execute(
            """
            SELECT l.*, s.name AS student_name
            FROM lessons l
            LEFT JOIN students s ON l.student_id = s.id
            WHERE l.student_id = ?
            ORDER BY l.date_time DESC
            """,
            (student_id,),
        )
        return [self._row_to_lesson(row) for row in cursor.fetchall()]

    def update(self, lesson: Lesson) -> None:
        if lesson.id is None:
            raise ValueError("Нельзя обновить урок без id")
        self.conn.execute(
            """
            UPDATE lessons
            SET student_id = ?, date_time = ?, duration = ?, price = ?, status = ?, topic = ?
            WHERE id = ?
            """,
            (
                lesson.student_id,
                lesson.date_time,
                lesson.duration,
                lesson.price,
                lesson.status,
                lesson.topic,
                lesson.id,
            ),
        )
        self.conn.commit()

    def update_status(self, lesson_id: int, status: str) -> None:
        """
        Меняет статус урока.
        Без commit(), так как изменение статуса часто связано с изменением баланса в сервисе.
        """
        self.conn.execute(
            "UPDATE lessons SET status = ? WHERE id = ?",
            (status, lesson_id),
        )
