from dataclasses import dataclass
from typing import Optional


@dataclass
class Student:
    name: str
    default_rate: float
    default_duration: int = 60
    balance: float = 0.0
    contact: Optional[str] = None
    notes: Optional[str] = None
    is_active: bool = True
    id: Optional[int] = None

    @property
    def is_debtor(self) -> bool:
        """Возвращает True, если у ученика отрицательный баланс (долг)."""
        return self.balance < 0

    @property
    def lessons_left_display(self) -> str:
        """Возвращает красивую строку для интерфейса: '3 ур.' или '1.5 ур.'"""
        if self.default_rate <= 0:
            return "0 ур."
        val = round(self.balance / self.default_rate, 1)
        # Если после точки ноль (например, 3.0), превращаем в целое число (3)
        formatted = int(val) if val.is_integer() else val
        return f"{formatted} ур."


@dataclass
class Lesson:
    student_id: int
    date_time: str          # Формат: 'YYYY-MM-DD HH:MM'
    price: float
    duration: int = 60
    status: str = "planned" # 'planned', 'done', 'canceled', 'missed'
    topic: Optional[str] = None
    id: Optional[int] = None
    # Дополнительное поле для удобного отображения имени в таблицах (не хранится в таблице lessons)
    student_name: Optional[str] = None


@dataclass
class Payment:
    student_id: int
    amount: float
    date: str               # Формат: 'YYYY-MM-DD'
    comment: Optional[str] = None
    id: Optional[int] = None
