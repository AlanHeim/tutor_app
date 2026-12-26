import sqlite3
from database.models import Payment


class PaymentRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    @staticmethod
    def _row_to_payment(row: sqlite3.Row) -> Payment:
        return Payment(
            id=row["id"],
            student_id=row["student_id"],
            amount=row["amount"],
            date=row["date"],
            comment=row["comment"],
        )

    def create(self, payment: Payment) -> Payment:
        """
        Создает запись о платеже.
        Без commit(), так как вызывается в одной транзакции с пополнением баланса ученика.
        """
        cursor = self.conn.execute(
            """
            INSERT INTO payments (student_id, amount, date, comment)
            VALUES (?, ?, ?, ?)
            """,
            (payment.student_id, payment.amount, payment.date, payment.comment),
        )
        payment.id = cursor.lastrowid
        return payment

    def get_by_student(self, student_id: int) -> list[Payment]:
        cursor = self.conn.execute(
            "SELECT * FROM payments WHERE student_id = ? ORDER BY date DESC, id DESC",
            (student_id,),
        )
        return [self._row_to_payment(row) for row in cursor.fetchall()]
