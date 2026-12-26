import customtkinter as ctk

from database.repositories import LessonRepository, PaymentRepository, StudentRepository
from services.tutor_service import TutorService
from ui.frames import LessonsFrame, StudentsFrame, DashboardFrame

class TutorApp(ctk.CTk):
    def __init__(
        self,
        service: TutorService,
        student_repo: StudentRepository,
        lesson_repo: LessonRepository,
        payment_repo: PaymentRepository,
    ):
        super().__init__()

        # Сохраняем зависимости, чтобы передавать их во вкладки
        self.service = service
        self.student_repo = student_repo
        self.lesson_repo = lesson_repo
        self.payment_repo = payment_repo

        # Настройка главного окна
        self.title("TutorApp — Учет уроков и финансов")
        self.geometry("1050x680")
        self.minsize(850, 550)

        # Настройка сетки: колонка 0 — боковое меню (фиксированная), колонка 1 — контент (растягивается)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self._create_sidebar()
        self._create_main_container()

        # Открываем первую вкладку по умолчанию
        self.select_frame("dashboard")

    def _create_sidebar(self) -> None:
        """Создает левую навигационную панель."""
        self.sidebar = ctk.CTkFrame(self, width=210, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        # Пустая строка 5 будет растягиваться и прижмет настройки темы к низу окна
        self.sidebar.grid_rowconfigure(5, weight=1)

        # Заголовок приложения
        logo_label = ctk.CTkLabel(
            self.sidebar,
            text="TutorApp",
            font=ctk.CTkFont(size=22, weight="bold"),
        )
        logo_label.grid(row=0, column=0, padx=20, pady=(25, 20))

        # Кнопки навигации
        self.nav_buttons: dict[str, ctk.CTkButton] = {}

        nav_items = [
            ("dashboard", "Главная / Сегодня"),
            ("students", "Ученики и балансы"),
            ("lessons", "Все уроки"),
        ]

        for idx, (key, title) in enumerate(nav_items, start=1):
            btn = ctk.CTkButton(
                self.sidebar,
                text=title,
                height=38,
                corner_radius=8,
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                hover_color=("gray75", "gray28"),
                anchor="w",
                command=lambda k=key: self.select_frame(k),
            )
            btn.grid(row=idx, column=0, padx=15, pady=5, sticky="ew")
            self.nav_buttons[key] = btn

        # Переключатель темы внизу боковой панели
        theme_label = ctk.CTkLabel(self.sidebar, text="Тема оформления:", anchor="w")
        theme_label.grid(row=6, column=0, padx=20, pady=(10, 0), sticky="w")

        self.theme_menu = ctk.CTkOptionMenu(
            self.sidebar,
            values=["System", "Dark", "Light"],
            command=self._change_appearance_mode,
        )
        self.theme_menu.grid(row=7, column=0, padx=20, pady=(5, 20), sticky="ew")

    def _create_main_container(self) -> None:
        """Создает правую область для отображения активной вкладки."""
        self.main_container = ctk.CTkFrame(self, corner_radius=12, fg_color="transparent")
        self.main_container.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")
        self.main_container.grid_rowconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)

        self.current_frame: ctk.CTkFrame | None = None

    def select_frame(self, name: str) -> None:
        for key, btn in self.nav_buttons.items():
            btn.configure(fg_color=("gray80", "gray25") if key == name else "transparent")

        if self.current_frame is not None:
            self.current_frame.destroy()

        if name == "dashboard":
            self.current_frame = DashboardFrame(
                self.main_container, self.service, self.student_repo, self.lesson_repo)
        elif name == "students":
            self.current_frame = StudentsFrame(self.main_container, self.service, self.student_repo)
            self.current_frame.grid(row=0, column=0, sticky="nsew")
            return
        elif name == "lessons":
            self.current_frame = LessonsFrame(
                self.main_container, self.service, self.student_repo, self.lesson_repo
            )
            self.current_frame.grid(row=0, column=0, sticky="nsew")
            return

        if self.current_frame is not None:
            self.current_frame.grid(row=0, column=0, sticky="nsew")


    @staticmethod
    def _change_appearance_mode(new_mode: str) -> None:
        ctk.set_appearance_mode(new_mode)
