import customtkinter as ctk

from database.connection import create_connection
from database.repositories import LessonRepository, PaymentRepository, StudentRepository
from services.tutor_service import TutorService
from ui.app import TutorApp
from utils.paths import get_db_path

def main() -> None:
    # Настройка базовой темы CustomTkinter
    ctk.set_appearance_mode("System")
    ctk.set_default_color_theme("blue")

    # 1. Подключаемся к БД в AppData\Local\TutorApp\tutor.db (миграции сработают сами)
    db_path = get_db_path()
    conn = create_connection(db_path)

    # 2. Собираем слои (Dependency Injection)
    student_repo = StudentRepository(conn)
    lesson_repo = LessonRepository(conn)
    payment_repo = PaymentRepository(conn)
    service = TutorService(conn, student_repo, lesson_repo, payment_repo)

    # 3. Запускаем интерфейс
    app = TutorApp(service, student_repo, lesson_repo, payment_repo)
    try:
        app.mainloop()
    finally:
        # Гарантированно закрываем соединение с БД при закрытии окна
        conn.close()

if __name__ == "__main__":
    main()
