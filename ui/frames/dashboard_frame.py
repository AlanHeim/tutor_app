from datetime import datetime
import customtkinter as ctk

from database.models import Lesson, Student
from database.repositories import LessonRepository, StudentRepository
from services.tutor_service import PAID_STATUSES, TutorService
from ui.modals import LessonModal, PaymentModal



class DashboardFrame(ctk.CTkFrame):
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

        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_kpi_cards()
        self._build_columns()
        self.refresh()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        header.grid_columnconfigure(0, weight=1)

        today_str = datetime.now().strftime("%d.%m.%Y")
        ctk.CTkLabel(
            header,
            text=f"Обзор дня • {today_str}",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            header,
            text="+ Запланировать урок",
            height=36,
            font=ctk.CTkFont(weight="bold"),
            command=self._open_add_lesson,
        ).grid(row=0, column=1, sticky="e")

    def _build_kpi_cards(self) -> None:
        """Создает 3 верхние карточки со статистикой."""
        cards_frame = ctk.CTkFrame(self, fg_color="transparent")
        cards_frame.grid(row=1, column=0, sticky="ew", pady=(0, 15))
        cards_frame.grid_columnconfigure((0, 1, 2), weight=1)

        # Карточка 1: Уроки сегодня
        self.card_today = self._create_stat_card(cards_frame, 0, "Уроков сегодня")
        # Карточка 2: Доход за месяц
        self.card_income = self._create_stat_card(cards_frame, 1, "Заработано за месяц")
        # Карточка 3: Долг учеников
        self.card_debt = self._create_stat_card(cards_frame, 2, "Общий долг учеников")

    @staticmethod
    def _create_stat_card(parent, col: int, title: str) -> tuple[ctk.CTkLabel, ctk.CTkLabel]:
        card = ctk.CTkFrame(parent, corner_radius=12)
        padx = (0, 8) if col == 0 else ((8, 0) if col == 2 else (4, 4))
        card.grid(row=0, column=col, sticky="nsew", padx=padx)

        ctk.CTkLabel(
            card,
            text=title,
            font=ctk.CTkFont(size=13),
            text_color=("gray40", "gray70"),
        ).pack(anchor="w", padx=18, pady=(14, 2))

        val_lbl = ctk.CTkLabel(card, text="—", font=ctk.CTkFont(size=22, weight="bold"))
        val_lbl.pack(anchor="w", padx=18, pady=(0, 2))

        sub_lbl = ctk.CTkLabel(
            card,
            text="",
            font=ctk.CTkFont(size=12),
            text_color=("gray45", "gray65"),
        )
        sub_lbl.pack(anchor="w", padx=18, pady=(0, 14))

        return val_lbl, sub_lbl

    def _build_columns(self) -> None:
        """Создает две колонки снизу: слева уроки на сегодня, справа должники."""
        cols = ctk.CTkFrame(self, fg_color="transparent")
        cols.grid(row=2, column=0, sticky="nsew")
        cols.grid_rowconfigure(0, weight=1)
        cols.grid_columnconfigure(0, weight=3)  # Левая колонка шире
        cols.grid_columnconfigure(1, weight=2)  # Правая колонка

        # Левый блок: Сегодня
        left_panel = ctk.CTkFrame(cols, corner_radius=12)
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left_panel.grid_rowconfigure(1, weight=1)
        left_panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            left_panel,
            text="Расписание на сегодня",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(15, 10))

        self.today_scroll = ctk.CTkScrollableFrame(left_panel, fg_color="transparent")
        self.today_scroll.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 10))
        self.today_scroll.grid_columnconfigure(0, weight=1)

        # Правый блок: Внимание к оплате
        right_panel = ctk.CTkFrame(cols, corner_radius=12)
        right_panel.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        right_panel.grid_rowconfigure(1, weight=1)
        right_panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            right_panel,
            text="Долги и низкий баланс",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(15, 10))

        self.debtors_scroll = ctk.CTkScrollableFrame(right_panel, fg_color="transparent")
        self.debtors_scroll.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 10))
        self.debtors_scroll.grid_columnconfigure(0, weight=1)

    def refresh(self) -> None:
        now = datetime.now()
        today_prefix = now.strftime("%Y-%m-%d")

        # 1. Данные за сегодня
        today_lessons = self.lesson_repo.get_by_date_range(
            f"{today_prefix} 00:00", f"{today_prefix} 23:59"
        )
        active_today = [l for l in today_lessons if l.status != "canceled"]
        done_today = [l for l in today_lessons if l.status in PAID_STATUSES]

        self.card_today[0].configure(text=f"{len(done_today)} из {len(active_today)}")
        self.card_today[1].configure(
            text="все уроки проведены" if active_today and len(done_today) == len(
                active_today) else "проведено / запланировано"
        )

        # 2. Данные за текущий месяц
        month_lessons = self.lesson_repo.get_by_date_range(
            now.strftime("%Y-%m-01 00:00"), now.strftime("%Y-%m-31 23:59")
        )
        paid_month = [l for l in month_lessons if l.status in PAID_STATUSES]
        month_income = sum(l.price for l in paid_month)
        month_hours = round(sum(l.duration for l in paid_month) / 60, 1)

        self.card_income[0].configure(text=f"{month_income:g} ₽", text_color="#2ECC71")
        self.card_income[1].configure(text=f"{len(paid_month)} ур. ({month_hours:g} ч.) за месяц")

        # 3. Долги по всем активным ученикам
        students = self.student_repo.get_all(only_active=True)
        debtors = [s for s in students if s.balance < 0]
        total_debt = sum(abs(s.balance) for s in debtors)

        self.card_debt[0].configure(
            text=f"{total_debt:g} ₽",
            text_color="#E74C3C" if total_debt > 0 else ("gray10", "gray90"),
        )
        self.card_debt[1].configure(
            text=f"у {len(debtors)} уч." if debtors else "долгов нет"
        )

        # Отрисовка списков
        self._render_today_list(today_lessons)
        self._render_attention_list(students)

    def _render_today_list(self, lessons: list[Lesson]) -> None:
        for w in self.today_scroll.winfo_children():
            w.destroy()

        if not lessons:
            ctk.CTkLabel(
                self.today_scroll,
                text="На сегодня уроков не запланировано.",
                text_color="gray",
            ).pack(pady=30)
            return

        for idx, lesson in enumerate(lessons):
            row = ctk.CTkFrame(self.today_scroll, corner_radius=8)
            row.grid(row=idx, column=0, sticky="ew", pady=4, padx=4)
            row.grid_columnconfigure(1, weight=1)

            # Время (берем только ЧЧ:ММ)
            time_part = lesson.date_time.split(" ")[1] if " " in lesson.date_time else lesson.date_time
            ctk.CTkLabel(
                row,
                text=time_part,
                font=ctk.CTkFont(size=14, weight="bold"),
            ).grid(row=0, column=0, padx=(12, 10), pady=10)

            # Имя и тема
            info = ctk.CTkFrame(row, fg_color="transparent")
            info.grid(row=0, column=1, sticky="w", pady=8)
            ctk.CTkLabel(
                info,
                text=lesson.student_name or f"Ученик #{lesson.student_id}",
                font=ctk.CTkFont(size=14, weight="bold"),
            ).pack(anchor="w")

            sub = f"{lesson.duration} мин • {lesson.price:g} ₽"
            if lesson.topic:
                sub += f" • {lesson.topic}"
            ctk.CTkLabel(info, text=sub, font=ctk.CTkFont(size=11), text_color="gray").pack(anchor="w")

            # Кнопки действий
            btns = ctk.CTkFrame(row, fg_color="transparent")
            btns.grid(row=0, column=2, padx=10, pady=8)

            if lesson.status == "planned":
                ctk.CTkButton(
                    btns,
                    text="✓",
                    width=34,
                    height=28,
                    fg_color="#27AE60",
                    hover_color="#219653",
                    command=lambda l_id=lesson.id: self._change_status(l_id, "done"),
                ).pack(side="left", padx=2)
                ctk.CTkButton(
                    btns,
                    text="✕",
                    width=34,
                    height=28,
                    fg_color="gray45",
                    hover_color="gray35",
                    command=lambda l_id=lesson.id: self._change_status(l_id, "canceled"),
                ).pack(side="left", padx=2)
            else:
                labels = {"done": ("Проведен", "#2ECC71"), "missed": ("Прогул", "#E67E22"),
                          "canceled": ("Отменен", "gray")}
                txt, col = labels.get(lesson.status, (lesson.status, "gray"))
                ctk.CTkLabel(btns, text=txt, font=ctk.CTkFont(size=12, weight="bold"), text_color=col).pack()

    def _render_attention_list(self, students: list[Student]) -> None:
        for w in self.debtors_scroll.winfo_children():
            w.destroy()

        # Берем тех, у кого долг (balance < 0) или не хватает на 1 урок (balance < default_rate)
        attention = [s for s in students if s.balance < s.default_rate]
        # Сортируем: сначала самые большие должники
        attention.sort(key=lambda s: s.balance)
        if not attention:
            ctk.CTkLabel(
                self.debtors_scroll,
                text="У всех учеников есть предоплата.",
                text_color="gray",
            ).pack(pady=30)
            return
        for idx, st in enumerate(attention):
            row = ctk.CTkFrame(self.debtors_scroll, corner_radius=8)
            row.grid(row=idx, column=0, sticky="ew", pady=4, padx=4)
            row.grid_columnconfigure(0, weight=1)

            info = ctk.CTkFrame(row, fg_color="transparent")
            info.grid(row=0, column=0, sticky="w", padx=12, pady=8)

            ctk.CTkLabel(info, text=st.name, font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w")

            is_debt = st.balance < 0
            bal_str = f"Долг: {abs(st.balance):g} ₽ ({st.lessons_left_display})" if is_debt else f"Остаток: {st.balance:g} ₽"
            ctk.CTkLabel(
                info,
                text=bal_str,
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color="#E74C3C" if is_debt else "#F39C12",
            ).pack(anchor="w")

            ctk.CTkButton(
                row,
                text="+ ₽",
                width=46,
                height=28,
                fg_color="#27AE60",
                hover_color="#219653",
                command=lambda s=st: self._open_payment(s),
            ).grid(row=0, column=1, padx=10)


    def _change_status(self, lesson_id: int, status: str) -> None:

        self.service.change_lesson_status(lesson_id, status)

        self.refresh()

    def _open_add_lesson(self) -> None:

        LessonModal(self, self.service, self.student_repo, self.lesson_repo, on_save_callback=self.refresh)

    def _open_payment(self, student: Student) -> None:

        PaymentModal(self, self.service, student=student, on_save_callback=self.refresh)
