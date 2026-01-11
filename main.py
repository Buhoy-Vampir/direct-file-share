"""
Точка входа в приложение
"""
import sys
import os
import traceback
from pathlib import Path

# Добавляем корневую директорию в путь
sys.path.insert(0, str(Path(__file__).parent))

try:
    from ui.main_window import MainWindow
    import config
    
    def main():
        """Основная функция"""
        # Инициализация директорий
        config.Config.init_directories()
        
        # Создание и запуск приложения
        app = MainWindow()
        app.run()
    
    if __name__ == "__main__":
        main()
        
except Exception as e:
    # Логирование ошибок при запуске
    error_log_path = Path("error.log")
    with open(error_log_path, 'w') as f:
        f.write(f"Error: {str(e)}\n")
        f.write(traceback.format_exc())
    
    # Показываем простое окно с ошибкой
    import tkinter as tk
    from tkinter import messagebox
    
    root = tk.Tk()
    root.withdraw()  # Скрываем основное окно
    
    messagebox.showerror(
        "Ошибка запуска",
        f"Не удалось запустить приложение:\n\n{str(e)}\n\n"
        f"Подробности в файле: {error_log_path}"
    )
