from datetime import datetime
import customtkinter as ctk

from database.models import Student
from database.repositories import StudentRepository
from services.tutor_service import TutorService
from ui.modals import PaymentModal, StudentModal



class StudentsFrame(ctk.CTkFrame):
    def __init__(self, parent, service: TutorService, student_repo: StudentRepository):
        super().__init__(parent, fg_color="transparent")
        self.service = service
        self.student_repo = student_repo

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_list_container()
        self.refresh()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        header.grid_columnconfigure(0, weight=1)

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            title_box,
            text="Ученики и балансы",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(anchor="w")

        self.debt_summary_label = ctk.CTkLabel(
            title_box,
            text="",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.debt_summary_label.pack(anchor="w", pady=(2, 0))

        add_btn = ctk.CTkButton(
            header,
            text="+ Добавить ученика",
            height=38,
            font=ctk.CTkFont(weight="bold"),
            command=self._open_add_modal,
        )
        add_btn.grid(row=0, column=1, sticky="e")

    def _build_list_container(self) -> None:
        self.scroll_frame = ctk.CTkScrollableFrame(self, corner_radius=12)
        self.scroll_frame.grid(row=1, column=0, sticky="nsew")
        self.scroll_frame.grid_columnconfigure(0, weight=1)

    def refresh(self) -> None:
        """Перерисовывает список учеников и пересчитывает общий долг."""
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        students = self.student_repo.get_all(only_active=True)

        # Подсчет общего долга (только отрицательные балансы)
        total_debt = sum(abs(s.balance) for s in students if s.balance < 0)
        debtors_count = sum(1 for s in students if s.balance < 0)

        if total_debt > 0:
            self.debt_summary_label.configure(
                text=f"Общий долг учеников: {total_debt:g} ₽ (должников: {debtors_count})",
                text_color="#E74C3C",
            )
        else:
            self.debt_summary_label.configure(
                text="Долгов нет — все уроки оплачены",
                text_color="#2ECC71",
            )

        if not students:
            ctk.CTkLabel(
                self.scroll_frame,
                text="Пока нет ни одного ученика. Нажмите «+ Добавить ученика».",
                font=ctk.CTkFont(size=15),
                text_color="gray",
            ).pack(pady=40)
            return

        for idx, student in enumerate(students):
            self._create_student_row(idx, student)

    def _quick_complete_lesson(self, student: Student, btn: ctk.CTkButton) -> None:
        """Мгновенно создает проведенный урок, блокирует кнопку на 1 сек и обновляет список."""
        # 1. Сразу блокируем кнопку от двойного клика и меняем её вид
        btn.configure(
            state="disabled",
            text="✓ Записано!",
            fg_color="#16A085",
        )

        # 2. Записываем урок и списываем оплату в БД
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        lesson = self.service.schedule_lesson(
            student_id=student.id,
            date_time=now_str,
            topic="Быстрая отметка урока",
        )
        self.service.change_lesson_status(lesson.id, "done")

        # 3. Через 1000 мс (1 секунду) перерисовываем список с актуальным балансом
        self.after(1000, self.refresh)

    def _create_student_row(self, row_idx: int, student: Student) -> None:
        card = ctk.CTkFrame(self.scroll_frame, corner_radius=10)
        card.grid(row=row_idx, column=0, sticky="ew", padx=5, pady=5)
        card.grid_columnconfigure(0, weight=1)

        # Левая часть: имя, ставка, контакт
        info_frame = ctk.CTkFrame(card, fg_color="transparent")
        info_frame.grid(row=0, column=0, sticky="w", padx=15, pady=10)

        ctk.CTkLabel(
            info_frame,
            text=student.name,
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(anchor="w")

        sub_info = f"Ставка: {student.default_rate:g} ₽ / {student.default_duration} мин"
        if student.contact:
            sub_info += f"  •  {student.contact}"

        ctk.CTkLabel(
            info_frame,
            text=sub_info,
            font=ctk.CTkFont(size=12),
            text_color=("gray40", "gray70"),
        ).pack(anchor="w", pady=(2, 0))

        # Правая часть: цветной баланс + кнопки
        actions_frame = ctk.CTkFrame(card, fg_color="transparent")
        actions_frame.grid(row=0, column=1, sticky="e", padx=15, pady=10)

        # Определяем цвет баланса
        if student.balance < 0:
            bal_color = "#E74C3C"  # Красный — долг
        elif student.balance < student.default_rate:
            bal_color = "#F39C12"  # Оранжевый — не хватает на следующий урок
        else:
            bal_color = "#2ECC71"  # Зеленый — предоплата есть

        bal_text = f"{student.balance:+g} ₽ ({student.lessons_left_display})" if student.balance != 0 else "0 ₽ (0 ур.)"
        ctk.CTkLabel(
            actions_frame,
            text=bal_text,
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=bal_color,
        ).pack(side="left", padx=(0, 15))

        quick_btn = ctk.CTkButton(
            actions_frame,
            text="✓ +Урок",
            width=85,
            height=32,
            fg_color="#2980B9",
            hover_color="#1F618D",
        )
        quick_btn.configure(command=lambda s=student, b=quick_btn: self._quick_complete_lesson(s, b))
        quick_btn.pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            actions_frame,
            text="+ Оплата",
            width=85,
            height=32,
            fg_color="#27AE60",
            hover_color="#219653",
            command=lambda s=student: self._open_payment_modal(s),
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            actions_frame,
            text="Ред.",
            width=55,
            height=32,
            fg_color="gray45",
            hover_color="gray35",
            command=lambda s=student: self._open_edit_modal(s),
        ).pack(side="left")

    def _open_add_modal(self) -> None:
        StudentModal(self, self.student_repo, on_save_callback=self.refresh)

    def _open_edit_modal(self, student: Student) -> None:
        StudentModal(self, self.student_repo, on_save_callback=self.refresh, student=student)

    def _open_payment_modal(self, student: Student) -> None:
        PaymentModal(self, self.service, student=student, on_save_callback=self.refresh)
