import sqlite3
from typing import Optional
from database.models import Student


class StudentRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    @staticmethod
    def _row_to_student(row: sqlite3.Row) -> Student:
        """Преобразует строку SQLite в объект Student."""
        return Student(
            id=row["id"],
            name=row["name"],
            default_rate=row["default_rate"],
            default_duration=row["default_duration"],
            balance=row["balance"],
            contact=row["contact"],
            notes=row["notes"],
            is_active=bool(row["is_active"]),
        )

    def create(self, student: Student) -> Student:
        cursor = self.conn.execute(
            """
            INSERT INTO students (name, default_rate, default_duration, balance, contact, notes, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student.name,
                student.default_rate,
                student.default_duration,
                student.balance,
                student.contact,
                student.notes,
                int(student.is_active),
            ),
        )
        self.conn.commit()
        student.id = cursor.lastrowid
        return student

    def get_by_id(self, student_id: int) -> Optional[Student]:
        cursor = self.conn.execute("SELECT * FROM students WHERE id = ?", (student_id,))
        row = cursor.fetchone()
        return self._row_to_student(row) if row else None

    def get_all(self, only_active: bool = True) -> list[Student]:
        if only_active:
            cursor = self.conn.execute(
                "SELECT * FROM students WHERE is_active = 1 ORDER BY name ASC"
            )
        else:
            cursor = self.conn.execute("SELECT * FROM students ORDER BY is_active DESC, name ASC")
        return [self._row_to_student(row) for row in cursor.fetchall()]

    def update(self, student: Student) -> None:
        if student.id is None:
            raise ValueError("Нельзя обновить ученика без id")
        self.conn.execute(
            """
            UPDATE students
            SET name = ?, default_rate = ?, default_duration = ?, contact = ?, notes = ?, is_active = ?
            WHERE id = ?
            """,
            (
                student.name,
                student.default_rate,
                student.default_duration,
                student.contact,
                student.notes,
                int(student.is_active),
                student.id,
            ),
        )
        self.conn.commit()

    def adjust_balance(self, student_id: int, delta: float) -> None:
        """
        Изменяет баланс на величину delta (+ пополнение, - списание).
        Примечание: без self.conn.commit(), так как вызывается внутри транзакции сервиса.
        """
        self.conn.execute(
            "UPDATE students SET balance = balance + ? WHERE id = ?",
            (delta, student_id),
        )
