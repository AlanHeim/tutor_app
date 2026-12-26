from datetime import date
from typing import Callable
import customtkinter as ctk

from database.models import Student
from services.tutor_service import TutorService

class PaymentModal(ctk.CTkToplevel):
    def __init__(
        self,
        parent,
        service: TutorService,
        student: Student,
        on_save_callback: Callable[[], None],
    ):
        super().__init__(parent)
        self.service = service
        self.student = student
        self.on_save_callback = on_save_callback

        self.title(f"Оплата: {student.name}")
        self.geometry("380x430")
        self.resizable(False, False)

        self.transient(parent)
        self.grab_set()

        self._build_ui()

    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=25, pady=20)

        # Информация о текущем балансе
        bal = self.student.balance
        status_text = f"Текущий долг: {abs(bal):g} ₽" if bal < 0 else f"Текущий баланс: {bal:g} ₽"
        ctk.CTkLabel(
            container,
            text=status_text,
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color="#E74C3C" if bal < 0 else "#2ECC71",
        ).pack(anchor="w", pady=(0, 15))

        # Сумма платежа
        ctk.CTkLabel(container, text="Сумма перевода (₽) *:", anchor="w").pack(fill="x")
        self.amount_entry = ctk.CTkEntry(container, placeholder_text="Например: 6000")
        self.amount_entry.pack(fill="x", pady=(2, 8))

        # Быстрые кнопки подстановки суммы (очень удобно для репетитора)
        quick_frame = ctk.CTkFrame(container, fg_color="transparent")
        quick_frame.pack(fill="x", pady=(0, 12))

        if bal < 0:
            ctk.CTkButton(
                quick_frame,
                text=f"Закрыть долг ({abs(bal):g} ₽)",
                height=26,
                fg_color="#E67E22",
                hover_color="#D35400",
                command=lambda: self._set_amount(abs(bal)),
            ).pack(side="left", padx=(0, 5))

        one_lesson = self.student.default_rate
        ctk.CTkButton(
            quick_frame,
            text=f"1 урок ({one_lesson:g} ₽)",
            height=26,
            fg_color="gray40",
            command=lambda: self._set_amount(one_lesson),
        ).pack(side="left")

        # Дата платежа
        ctk.CTkLabel(container, text="Дата (ГГГГ-ММ-ДД) *:", anchor="w").pack(fill="x")
        self.date_entry = ctk.CTkEntry(container)
        self.date_entry.insert(0, date.today().isoformat())
        self.date_entry.pack(fill="x", pady=(2, 12))

        # Комментарий
        ctk.CTkLabel(container, text="Комментарий:", anchor="w").pack(fill="x")
        self.comment_entry = ctk.CTkEntry(container, placeholder_text="Например: За 4 урока / На Сбер")
        self.comment_entry.pack(fill="x", pady=(2, 10))

        self.error_label = ctk.CTkLabel(container, text="", text_color="#E74C3C")
        self.error_label.pack(fill="x")

        ctk.CTkButton(
            container,
            text="Записать платеж",
            height=38,
            font=ctk.CTkFont(weight="bold"),
            command=self._save,
        ).pack(fill="x", side="bottom")

    def _set_amount(self, value: float) -> None:
        self.amount_entry.delete(0, "end")
        self.amount_entry.insert(0, f"{value:g}")

    def _save(self) -> None:
        try:
            amount = float(self.amount_entry.get().strip().replace(",", "."))
            if amount <= 0:
                raise ValueError
        except ValueError:
            self.error_label.configure(text="Введите корректную сумму больше 0")
            return

        raw_date = self.date_entry.get().strip() or date.today().isoformat()
        try:
            pay_date = date.fromisoformat(raw_date).isoformat()
        except ValueError:
            self.error_label.configure(text="Неверная дата. Используйте формат ГГГГ-ММ-ДД")
            return

        comment = self.comment_entry.get().strip() or None

        self.service.register_payment(
            student_id=self.student.id,
            amount=amount,
            payment_date=pay_date,
            comment=comment,
        )
        self.on_save_callback()
        self.destroy()
