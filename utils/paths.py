import os
import sys
from pathlib import Path


def get_app_data_dir() -> Path:
    """
    Возвращает папку для хранения пользовательских данных (базы данных, бэкапов).
    На Windows это C:\\Users\\<User>\\AppData\\Local\\TutorApp
    """
    if sys.platform == "win32":
        base_dir = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        # На случай запуска на Linux/macOS (например, для вашего GitHub)
        base_dir = Path.home() / ".local" / "share"

    app_dir = base_dir / "TutorApp"
    # Создаем папку автоматически, если ее еще нет
    app_dir.mkdir(parents=True, exist_ok=True)
    return app_dir


def get_db_path(db_name: str = "tutor.db") -> Path:
    """Возвращает полный безопасный путь к файлу базы данных."""
    return get_app_data_dir() / db_name


def get_resource_path(relative_path: str) -> Path:
    """
    Возвращает путь к вшитым ресурсам (иконкам и т.д.).
    Работает как при обычном запуске Python, так и внутри PyInstaller (.exe).
    """
    if hasattr(sys, "_MEIPASS"):
        # PyInstaller создает временную папку и кладет путь в sys._MEIPASS
        base_path = Path(sys._MEIPASS)
    else:
        # Обычный запуск из исходников: берем корень проекта (на уровень выше utils/)
        base_path = Path(__file__).resolve().parent.parent

    return base_path / relative_path

