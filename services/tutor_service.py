import sqlite3
from datetime import date
from typing import Optional

from database.models import Lesson, Payment
from database.repositories import LessonRepository, PaymentRepository, StudentRepository

# Статусы, за которые со счета ученика списывается оплата
PAID_STATUSES = {"done", "missed"}
# Статусы, при которых деньги не списываются
UNPAID_STATUSES = {"planned", "canceled"}


class TutorService:
    def __init__(
        self,
        conn: sqlite3.Connection,
        student_repo: StudentRepository,
        lesson_repo: LessonRepository,
        payment_repo: PaymentRepository,
    ):
        self.conn = conn
        self.students = student_repo
        self.lessons = lesson_repo
        self.payments = payment_repo

    def schedule_lesson(
        self,
        student_id: int,
        date_time: str,
        price: Optional[float] = None,
        duration: Optional[int] = None,
        topic: Optional[str] = None,
    ) -> Lesson:
        """
        Создает новый запланированный урок.
        Если цена или длительность не переданы, берет базовые значения из профиля ученика.
        """
        student = self.students.get_by_id(student_id)
        if not student:
            raise ValueError(f"Ученик с id={student_id} не найден")

        final_price = price if price is not None else student.default_rate
        final_duration = duration if duration is not None else student.default_duration

        lesson = Lesson(
            student_id=student_id,
            date_time=date_time,
            price=final_price,
            duration=final_duration,
            status="planned",
            topic=topic,
        )
        with self.conn:
            return self.lessons.create(lesson)

    def create_and_complete_lesson(
        self,
        student_id: int,
        date_time: str,
        topic: str = "Быстрая отметка урока",
    ) -> Lesson:
        """Создаёт уже проведённый урок и списывает оплату в одной транзакции."""
        student = self.students.get_by_id(student_id)
        if not student:
            raise ValueError(f"Ученик с id={student_id} не найден")

        lesson = Lesson(
            student_id=student_id,
            date_time=date_time,
            price=student.default_rate,
            duration=student.default_duration,
            status="done",
            topic=topic,
        )

        with self.conn:
            created = self.lessons.create(lesson)
            self.students.adjust_balance(student_id, -student.default_rate)

        return created


    def change_lesson_status(self, lesson_id: int, new_status: str) -> None:
        """
        Меняет статус урока и автоматически корректирует баланс ученика.
        """
        if new_status not in (PAID_STATUSES | UNPAID_STATUSES):
            raise ValueError(f"Неизвестный статус урока: {new_status}")

        lesson = self.lessons.get_by_id(lesson_id)
        if not lesson:
            raise ValueError(f"Урок с id={lesson_id} не найден")

        old_status = lesson.status
        if old_status == new_status:
            return  # Статус не изменился, ничего не делаем

        # Вычисляем, нужно ли изменить баланс ученика
        balance_delta = 0.0
        if old_status in UNPAID_STATUSES and new_status in PAID_STATUSES:
            # Урок стал проведенным или прогулянным -> списываем стоимость
            balance_delta = -lesson.price
        elif old_status in PAID_STATUSES and new_status in UNPAID_STATUSES:
            # Ошибочно нажали "Проведен", а теперь отменили/вернули в план -> возвращаем деньги
            balance_delta = lesson.price

        # Выполняем обновление статуса и баланса в одной атомарной транзакции
        with self.conn:
            self.lessons.update_status(lesson_id, new_status)
            if balance_delta != 0.0:
                self.students.adjust_balance(lesson.student_id, balance_delta)

    def register_payment(
        self,
        student_id: int,
        amount: float,
        payment_date: Optional[str] = None,
        comment: Optional[str] = None,
    ) -> Payment:
        """
        Регистрирует поступление денег от ученика и увеличивает его баланс.
        """
        if amount <= 0:
            raise ValueError("Сумма платежа должна быть больше нуля")

        student = self.students.get_by_id(student_id)
        if not student:
            raise ValueError(f"Ученик с id={student_id} не найден")

        final_date = payment_date or date.today().isoformat()
        payment = Payment(
            student_id=student_id,
            amount=amount,
            date=final_date,
            comment=comment,
        )

        with self.conn:
            created_payment = self.payments.create(payment)
            self.students.adjust_balance(student_id, amount)

        return created_payment
