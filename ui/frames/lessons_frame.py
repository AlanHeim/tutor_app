from datetime import datetime
import customtkinter as ctk

from database.models import Lesson
from database.repositories import LessonRepository, StudentRepository
from services.tutor_service import TutorService
from ui.modals import LessonModal

STATUS_LABELS = {
    "planned": ("Запланирован", "#3498DB"),
    "done": ("Проведен", "#2ECC71"),
    "missed": ("Прогул (оплач.)", "#E67E22"),
    "canceled": ("Отменен", "gray"),
}

class LessonsFrame(ctk.CTkFrame):
    def __init__(
        self,
        parent,
        service: TutorService,
        student_repo: StudentRepository,
        lesson_repo: LessonRepository,
    ):
        super().__init__(parent, fg_color="transparent")
        self.service = service
        self.student_repo = student_repo
        self.lesson_repo = lesson_repo

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_list_container()
        self.refresh()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Расписание и история уроков",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).grid(row=0, column=0, sticky="w")

        controls = ctk.CTkFrame(header, fg_color="transparent")
        controls.grid(row=0, column=1, sticky="e")

        self.filter_var = ctk.StringVar(value="Предстоящие")
        self.filter_switch = ctk.CTkSegmentedButton(
            controls,
            values=["Предстоящие", "Этот месяц", "Все уроки"],
            variable=self.filter_var,
            command=lambda _: self.refresh(),
        )
        self.filter_switch.pack(side="left", padx=(0, 12))

        ctk.CTkButton(
            controls,
            text="+ Новый урок",
            height=36,
            font=ctk.CTkFont(weight="bold"),
            command=self._open_add_modal,
        ).pack(side="left")

    def _build_list_container(self) -> None:
        self.scroll_frame = ctk.CTkScrollableFrame(self, corner_radius=12)
        self.scroll_frame.grid(row=1, column=0, sticky="nsew")
        self.scroll_frame.grid_columnconfigure(0, weight=1)

    def refresh(self) -> None:
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        now = datetime.now()
        mode = self.filter_var.get()

        if mode == "Предстоящие":
            start_dt = now.strftime("%Y-%m-%d %H:%M")
            raw_lessons = self.lesson_repo.get_by_date_range(start_dt, "2099-12-31 23:59")
            # Показываем только те, что еще в статусе "Запланирован"
            lessons = [l for l in raw_lessons if l.status == "planned"]
        elif mode == "Этот месяц":
            start_dt = now.strftime("%Y-%m-01 00:00")
            end_dt = now.strftime("%Y-%m-31 23:59")
            lessons = self.lesson_repo.get_by_date_range(start_dt, end_dt)
        else:
            lessons = self.lesson_repo.get_by_date_range("2000-01-01 00:00", "2099-12-31 23:59")
            lessons.reverse()  # В общем архиве свежие сверху

        if not lessons:
            ctk.CTkLabel(
                self.scroll_frame,
                text="Занятий за выбранный период не найдено.",
                font=ctk.CTkFont(size=15),
                text_color="gray",
            ).pack(pady=40)
            return

        for idx, lesson in enumerate(lessons):
            self._create_lesson_row(idx, lesson)

    def _create_lesson_row(self, row_idx: int, lesson: Lesson) -> None:
        card = ctk.CTkFrame(self.scroll_frame, corner_radius=10)
        card.grid(row=row_idx, column=0, sticky="ew", padx=5, pady=5)
        card.grid_columnconfigure(1, weight=1)

        # Колонка 0: Дата и время
        dt_box = ctk.CTkFrame(card, fg_color="transparent", width=130)
        dt_box.grid(row=0, column=0, sticky="w", padx=(15, 10), pady=10)

        ctk.CTkLabel(
            dt_box,
            text=lesson.date_time,
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor="w")

        ctk.CTkLabel(
            dt_box,
            text=f"{lesson.duration} мин • {lesson.price:g} ₽",
            font=ctk.CTkFont(size=12),
            text_color=("gray40", "gray70"),
        ).pack(anchor="w")

        # Колонка 1: Ученик и тема
        info_box = ctk.CTkFrame(card, fg_color="transparent")
        info_box.grid(row=0, column=1, sticky="w", padx=10, pady=10)

        ctk.CTkLabel(
            info_box,
            text=lesson.student_name or f"Ученик #{lesson.student_id}",
            font=ctk.CTkFont(size=15, weight="bold"),
        ).pack(anchor="w")

        if lesson.topic:
            ctk.CTkLabel(
                info_box,
                text=f"Тема: {lesson.topic}",
                font=ctk.CTkFont(size=12),
                text_color=("gray40", "gray70"),
            ).pack(anchor="w")

        # Колонка 2: Статус и кнопки быстрых действий
        actions_box = ctk.CTkFrame(card, fg_color="transparent")
        actions_box.grid(row=0, column=2, sticky="e", padx=15, pady=10)

        status_text, status_color = STATUS_LABELS.get(lesson.status, (lesson.status, "gray"))
        ctk.CTkLabel(
            actions_box,
            text=status_text,
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=status_color,
        ).pack(side="left", padx=(0, 12))

        if lesson.status != "done":
            ctk.CTkButton(
                actions_box,
                text="✓ Проведен",
                width=90,
                height=30,
                fg_color="#27AE60",
                hover_color="#219653",
                command=lambda l_id=lesson.id: self._set_status(l_id, "done"),
            ).pack(side="left", padx=2)

        if lesson.status != "canceled":
            ctk.CTkButton(
                actions_box,
                text="✕ Отмена",
                width=80,
                height=30,
                fg_color="gray45",
                hover_color="gray35",
                command=lambda l_id=lesson.id: self._set_status(l_id, "canceled"),
            ).pack(side="left", padx=2)

        ctk.CTkButton(
            actions_box,
            text="Ред.",
            width=50,
            height=30,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=lambda l=lesson: self._open_edit_modal(l),
        ).pack(side="left", padx=(4, 0))

    def _set_status(self, lesson_id: int, new_status: str) -> None:
        self.service.change_lesson_status(lesson_id, new_status)
        self.refresh()

    def _open_add_modal(self) -> None:
        LessonModal(self, self.service, self.student_repo, self.lesson_repo, on_save_callback=self.refresh)

    def _open_edit_modal(self, lesson: Lesson) -> None:
        LessonModal(self, self.service, self.student_repo, self.lesson_repo, on_save_callback=self.refresh, lesson=lesson)
