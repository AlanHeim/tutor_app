from typing import Callable, Optional
import customtkinter as ctk

from database.models import Student
from database.repositories import StudentRepository

class StudentModal(ctk.CTkToplevel):
    def __init__(
        self,
        parent,
        student_repo: StudentRepository,
        on_save_callback: Callable[[], None],
        student: Optional[Student] = None,
    ):
        super().__init__(parent)
        self.student_repo = student_repo
        self.on_save_callback = on_save_callback
        self.student = student

        self.title("Редактировать ученика" if student else "Новый ученик")
        self.geometry("420x480")
        self.resizable(False, False)

        # Делаем окно модальным (блокирует клики по главному окну, пока не закроем)
        self.transient(parent)
        self.grab_set()

        self._build_ui()
        if self.student:
            self._fill_data()

    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=25, pady=20)

        # Имя
        ctk.CTkLabel(container, text="Имя ученика *:", anchor="w").pack(fill="x")
        self.name_entry = ctk.CTkEntry(container, placeholder_text="Например: Анна (мама Елена)")
        self.name_entry.pack(fill="x", pady=(2, 12))

        # Ставка и длительность в одну строку
        row_frame = ctk.CTkFrame(container, fg_color="transparent")
        row_frame.pack(fill="x", pady=(0, 12))
        row_frame.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(row_frame, text="Ставка за урок (₽) *:", anchor="w").grid(row=0, column=0, sticky="w", padx=(0, 5))
        self.rate_entry = ctk.CTkEntry(row_frame, placeholder_text="1500")
        self.rate_entry.grid(row=1, column=0, sticky="ew", padx=(0, 5))

        ctk.CTkLabel(row_frame, text="Длительность (мин) *:", anchor="w").grid(row=0, column=1, sticky="w", padx=(5, 0))
        self.duration_entry = ctk.CTkEntry(row_frame)
        self.duration_entry.insert(0, "60")
        self.duration_entry.grid(row=1, column=1, sticky="ew", padx=(5, 0))

        # Контакт
        ctk.CTkLabel(container, text="Контакт (Telegram / WhatsApp):", anchor="w").pack(fill="x")
        self.contact_entry = ctk.CTkEntry(container, placeholder_text="@username или телефон")
        self.contact_entry.pack(fill="x", pady=(2, 12))

        # Заметки
        ctk.CTkLabel(container, text="Заметки (часовой пояс, цель, уровень):", anchor="w").pack(fill="x")
        self.notes_textbox = ctk.CTkTextbox(container, height=80)
        self.notes_textbox.pack(fill="x", pady=(2, 12))

        # Метка для вывода ошибок валидации
        self.error_label = ctk.CTkLabel(container, text="", text_color="#E74C3C")
        self.error_label.pack(fill="x", pady=(0, 8))

        # Кнопка сохранения
        save_btn = ctk.CTkButton(
            container,
            text="Сохранить",
            height=40,
            font=ctk.CTkFont(weight="bold"),
            command=self._save,
        )
        save_btn.pack(fill="x", side="bottom")

    def _fill_data(self) -> None:
        self.name_entry.insert(0, self.student.name)
        self.rate_entry.insert(0, str(int(self.student.default_rate) if self.student.default_rate.is_integer() else self.student.default_rate))
        self.duration_entry.delete(0, "end")
        self.duration_entry.insert(0, str(self.student.default_duration))
        if self.student.contact:
            self.contact_entry.insert(0, self.student.contact)
        if self.student.notes:
            self.notes_textbox.insert("1.0", self.student.notes)

    def _save(self) -> None:
        name = self.name_entry.get().strip()
        if not name:
            self.error_label.configure(text="Введите имя ученика")
            return

        try:
            rate = float(self.rate_entry.get().strip().replace(",", "."))
            duration = int(self.duration_entry.get().strip())
            if rate <= 0 or duration <= 0:
                raise ValueError
        except ValueError:
            self.error_label.configure(text="Ставка и длительность должны быть числами > 0")
            return

        contact = self.contact_entry.get().strip() or None
        notes = self.notes_textbox.get("1.0", "end").strip() or None

        if self.student:
            self.student.name = name
            self.student.default_rate = rate
            self.student.default_duration = duration
            self.student.contact = contact
            self.student.notes = notes
            self.student_repo.update(self.student)
        else:
            new_student = Student(
                name=name,
                default_rate=rate,
                default_duration=duration,
                contact=contact,
                notes=notes,
            )
            self.student_repo.create(new_student)

        self.on_save_callback()
        self.destroy()
