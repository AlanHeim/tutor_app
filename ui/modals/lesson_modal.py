from datetime import datetime
from typing import Callable, Optional
import customtkinter as ctk

from database.models import Lesson, Student
from database.repositories import LessonRepository, StudentRepository
from services.tutor_service import TutorService

class LessonModal(ctk.CTkToplevel):
    def __init__(
        self,
        parent,
        service: TutorService,
        student_repo: StudentRepository,
        lesson_repo: LessonRepository,
        on_save_callback: Callable[[], None],
        lesson: Optional[Lesson] = None,
    ):
        super().__init__(parent)
        self.service = service
        self.student_repo = student_repo
        self.lesson_repo = lesson_repo
        self.on_save_callback = on_save_callback
        self.lesson = lesson

        self.title("Редактировать урок" if lesson else "Запланировать урок")
        self.geometry("430x480")
        self.resizable(False, False)

        self.transient(parent)
        self.grab_set()

        # Загружаем активных учеников для выпадающего списка
        self.students: list[Student] = self.student_repo.get_all(only_active=True)
        # Словарь для быстрого поиска объекта Student по строке в меню
        self.student_map: dict[str, Student] = {f"{s.name} (ID: {s.id})": s for s in self.students}

        self._build_ui()
        if self.lesson:
            self._fill_data()
        elif self.students:
            # При создании нового урока сразу подставляем ставку и длительность первого ученика
            first_key = next(iter(self.student_map.keys()))
            self._on_student_selected(first_key)

    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=25, pady=20)

        # Выбор ученика
        ctk.CTkLabel(container, text="Ученик *:", anchor="w").pack(fill="x")
        student_names = list(self.student_map.keys()) if self.student_map else ["Нет активных учеников"]
        self.student_menu = ctk.CTkOptionMenu(
            container,
            values=student_names,
            command=self._on_student_selected,
        )
        self.student_menu.pack(fill="x", pady=(2, 12))

        # Дата и время в одну строку
        dt_frame = ctk.CTkFrame(container, fg_color="transparent")
        dt_frame.pack(fill="x", pady=(0, 12))
        dt_frame.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(dt_frame, text="Дата (ГГГГ-ММ-ДД) *:", anchor="w").grid(row=0, column=0, sticky="w", padx=(0, 5))
        self.date_entry = ctk.CTkEntry(dt_frame)
        self.date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.date_entry.grid(row=1, column=0, sticky="ew", padx=(0, 5))

        ctk.CTkLabel(dt_frame, text="Время (ЧЧ:ММ) *:", anchor="w").grid(row=0, column=1, sticky="w", padx=(5, 0))
        self.time_entry = ctk.CTkEntry(dt_frame, placeholder_text="15:00")
        self.time_entry.insert(0, "15:00")
        self.time_entry.grid(row=1, column=1, sticky="ew", padx=(5, 0))

        # Цена и длительность (подставляются сами, но можно изменить)
        pd_frame = ctk.CTkFrame(container, fg_color="transparent")
        pd_frame.pack(fill="x", pady=(0, 12))
        pd_frame.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(pd_frame, text="Стоимость урока (₽) *:", anchor="w").grid(row=0, column=0, sticky="w", padx=(0, 5))
        self.price_entry = ctk.CTkEntry(pd_frame)
        self.price_entry.grid(row=1, column=0, sticky="ew", padx=(0, 5))

        ctk.CTkLabel(pd_frame, text="Длительность (мин) *:", anchor="w").grid(row=0, column=1, sticky="w", padx=(5, 0))
        self.duration_entry = ctk.CTkEntry(pd_frame)
        self.duration_entry.grid(row=1, column=1, sticky="ew", padx=(5, 0))

        # Тема занятия / ДЗ
        ctk.CTkLabel(container, text="Тема занятия / Домашнее задание:", anchor="w").pack(fill="x")
        self.topic_textbox = ctk.CTkTextbox(container, height=75)
        self.topic_textbox.pack(fill="x", pady=(2, 10))

        self.error_label = ctk.CTkLabel(container, text="", text_color="#E74C3C")
        self.error_label.pack(fill="x")

        save_btn = ctk.CTkButton(
            container,
            text="Сохранить урок",
            height=40,
            font=ctk.CTkFont(weight="bold"),
            state="normal" if self.students else "disabled",
            command=self._save,
        )
        save_btn.pack(side="bottom", fill="x")

    def _on_student_selected(self, selected_label: str) -> None:
        """Автоматически подставляет базовую ставку и длительность выбранного ученика."""
        student = self.student_map.get(selected_label)
        if not student:
            return

        self.price_entry.delete(0, "end")
        self.price_entry.insert(0, f"{student.default_rate:g}")

        self.duration_entry.delete(0, "end")
        self.duration_entry.insert(0, str(student.default_duration))

    def _fill_data(self) -> None:
        # Находим нужного ученика в выпадающем списке
        for label, st in self.student_map.items():
            if st.id == self.lesson.student_id:
                self.student_menu.set(label)
                break

        # Разделяем 'YYYY-MM-DD HH:MM' на дату и время
        parts = self.lesson.date_time.split(" ")
        self.date_entry.delete(0, "end")
        self.date_entry.insert(0, parts[0])
        if len(parts) > 1:
            self.time_entry.delete(0, "end")
            self.time_entry.insert(0, parts[1])

        self.price_entry.delete(0, "end")
        self.price_entry.insert(0, f"{self.lesson.price:g}")

        self.duration_entry.delete(0, "end")
        self.duration_entry.insert(0, str(self.lesson.duration))

        if self.lesson.topic:
            self.topic_textbox.insert("1.0", self.lesson.topic)

        # Если урок уже оплачен/проведён, блокируем смену ученика и цены, чтобы не сломать баланс
        if self.lesson.status in ("done", "missed"):
            self.student_menu.configure(state="disabled")
            self.price_entry.configure(state="disabled")
            self.error_label.configure(
                text="Для изменения цены или ученика сначала отмените урок",
                text_color="#F39C12",
            )

    def _save(self) -> None:
        selected_student = self.student_map.get(self.student_menu.get())
        if not selected_student:
            self.error_label.configure(text="Выберите ученика")
            return

        date_str = self.date_entry.get().strip()
        time_str = self.time_entry.get().strip()
        try:
            # Проверяем корректность формата даты и времени
            dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
            formatted_dt = dt.strftime("%Y-%m-%d %H:%M")
        except ValueError:
            self.error_label.configure(text="Формат даты: ГГГГ-ММ-ДД, времени: ЧЧ:ММ")
            return

        try:
            price = float(self.price_entry.get().strip().replace(",", "."))
            duration = int(self.duration_entry.get().strip())
            if price < 0 or duration <= 0:
                raise ValueError
        except ValueError:
            self.error_label.configure(text="Проверьте цену и длительность")
            return

        topic = self.topic_textbox.get("1.0", "end").strip() or None

        if self.lesson:
            if self.lesson.status not in ("done", "missed"):
                self.lesson.student_id = selected_student.id
                self.lesson.price = price
            self.lesson.date_time = formatted_dt
            self.lesson.duration = duration
            self.lesson.topic = topic
            self.lesson_repo.update(self.lesson)
        else:
            self.service.schedule_lesson(
                student_id=selected_student.id,
                date_time=formatted_dt,
                price=price,
                duration=duration,
                topic=topic,
            )

        self.on_save_callback()
        self.destroy()
