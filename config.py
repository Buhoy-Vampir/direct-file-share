"""
Конфигурация приложения
"""
import os
import json
from pathlib import Path

class Config:
    # Пути
    BASE_DIR = Path(__file__).parent
    DOWNLOADS_DIR = BASE_DIR / "downloads"
    LOGS_DIR = BASE_DIR / "logs"
    ICONS_DIR = BASE_DIR / "icons"
    
    # Настройки сети
    DEFAULT_PORT = 8888
    BUFFER_SIZE = 8192  # 8KB chunks
    CONNECTION_TIMEOUT = 30  # секунд
    
    # Настройки приложения
    CODE_LENGTH = 6
    MAX_FILE_SIZE = 1024 * 1024 * 100  # 100MB максимум
    AUTO_OPEN_FOLDER = True  # Открывать папку после загрузки
    
    # Настройки UI
    WINDOW_WIDTH = 500
    WINDOW_HEIGHT = 400
    THEME_COLOR = "#2c3e50"  # Темно-синий
    ACCENT_COLOR = "#3498db"  # Голубой
    
    @classmethod
    def init_directories(cls):
        """Создает необходимые директории"""
        cls.DOWNLOADS_DIR.mkdir(exist_ok=True)
        cls.LOGS_DIR.mkdir(exist_ok=True)
        cls.ICONS_DIR.mkdir(exist_ok=True)
    
    @classmethod
    def get_config_path(cls):
        """Путь к файлу конфигурации"""
        return cls.BASE_DIR / "config.json"
    
    @classmethod
    def save_settings(cls, settings):
        """Сохраняет настройки в JSON"""
        with open(cls.get_config_path(), 'w') as f:
            json.dump(settings, f, indent=2)
    
    @classmethod
    def load_settings(cls):
        """Загружает настройки из JSON"""
        config_path = cls.get_config_path()
        if config_path.exists():
            with open(config_path, 'r') as f:
                return json.load(f)
        return {}
