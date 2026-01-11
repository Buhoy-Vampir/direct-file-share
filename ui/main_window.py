"""
Главное окно приложения
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import threading

import config
from src.sender import FileSender
from src.receiver import FileReceiver
from src.utils import file_utils, code_generator

class MainWindow:
    """Главное окно приложения"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Direct File Share")
        self.root.geometry(f"{config.Config.WINDOW_WIDTH}x{config.Config.WINDOW_HEIGHT}")
        
        # Центрирование окна
        self.center_window()
        
        # Инициализация
        self.sender = FileSender()
        self.receiver = FileReceiver()
        
        # Настройки
        self.selected_file = None
        self.current_mode = None  # 'send' или 'receive'
        
        # Настройка иконки
        self.set_icon()
        
        # Создание UI
        self.create_widgets()
        
        # Настройка колбэков
        self.setup_callbacks()
        
        # Инициализация директорий
        config.Config.init_directories()
    
    def center_window(self):
        """Центрирует окно на экране"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def set_icon(self):
        """Устанавливает иконку приложения"""
        icon_path = config.Config.ICONS_DIR / "app.ico"
        if icon_path.exists():
            try:
                self.root.iconbitmap(str(icon_path))
            except:
                pass
    
    def create_widgets(self):
        """Создает виджеты интерфейса"""
        # Основной фрейм
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Заголовок
        title_label = ttk.Label(
            main_frame,
            text="📁 Direct File Share",
            font=("Arial", 20, "bold"),
            foreground=config.Config.THEME_COLOR
        )
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 30))
        
        # Кнопки выбора режима
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=1, column=0, columnspan=2, pady=(0, 20))
        
        self.send_btn = ttk.Button(
            button_frame,
            text="📤 Отправить файл",
            command=self.start_sending_mode,
            width=20
        )
        self.send_btn.grid(row=0, column=0, padx=5)
        
        self.receive_btn = ttk.Button(
            button_frame,
            text="📥 Получить файл",
            command=self.start_receiving_mode,
            width=20
        )
        self.receive_btn.grid(row=0, column=1, padx=5)
        
        # Область перетаскивания файла
        self.drop_area = tk.Label(
            main_frame,
            text="Перетащите файл сюда\nили нажмите для выбора",
            relief="solid",
            borderwidth=2,
            background="#f8f9fa",
            foreground="#6c757d",
            font=("Arial", 12),
            cursor="hand2",
            height=8
        )
        self.drop_area.grid(row=2, column=0, columnspan=2, pady=10, sticky=(tk.W, tk.E))
        self.drop_area.grid_remove()  # Скрываем изначально
        
        # Привязываем события перетаскивания
        self.drop_area.bind("<Button-1>", self.browse_file)
        self.drop_area.bind("<Enter>", lambda e: self.drop_area.config(bg="#e9ecef"))
        self.drop_area.bind("<Leave>", lambda e: self.drop_area.config(bg="#f8f9fa"))
        
        # Информация о выбранном файле
        self.file_info_label = ttk.Label(
            main_frame,
            text="",
            font=("Arial", 10),
            foreground=config.Config.ACCENT_COLOR
        )
        self.file_info_label.grid(row=3, column=0, columnspan=2, pady=5)
        self.file_info_label.grid_remove()
        
        # Поле для ввода кода (для режима получения)
        self.code_frame = ttk.Frame(main_frame)
        self.code_frame.grid(row=4, column=0, columnspan=2, pady=10)
        self.code_frame.grid_remove()
        
        ttk.Label(self.code_frame, text="Введите код отправителя:").grid(row=0, column=0, sticky=tk.W)
        
        self.code_entry = ttk.Entry(self.code_frame, font=("Arial", 14), width=10, justify="center")
        self.code_entry.grid(row=1, column=0, pady=5)
        
        self.connect_btn = ttk.Button(
            self.code_frame,
            text="Подключиться и скачать",
            command=self.start_receiving
        )
        self.connect_btn.grid(row=2, column=0, pady=5)
        
        # Отображение кода (для режима отправки)
        self.code_display_frame = ttk.Frame(main_frame)
        self.code_display_frame.grid(row=5, column=0, columnspan=2, pady=10)
        self.code_display_frame.grid_remove()
        
        ttk.Label(self.code_display_frame, text="Ваш код:").grid(row=0, column=0, sticky=tk.W)
        
        self.code_label = ttk.Label(
            self.code_display_frame,
            text="---",
            font=("Arial", 18, "bold"),
            foreground=config.Config.THEME_COLOR
        )
        self.code_label.grid(row=1, column=0, pady=5)
        
        # Прогресс-бар
        self.progress_frame = ttk.Frame(main_frame)
        self.progress_frame.grid(row=6, column=0, columnspan=2, pady=10)
        self.progress_frame.grid_remove()
        
        self.progress_label = ttk.Label(self.progress_frame, text="")
        self.progress_label.grid(row=0, column=0, pady=(0, 5))        
        self.progress_bar = ttk.Progressbar(
        self.progress_frame,length=300,mode='determinate'
        )
        self.progress_bar.grid(row=1, column=0)
        
        self.progress_percent = ttk.Label(self.progress_frame, text="0%")
        self.progress_percent.grid(row=1, column=1, padx=5)
        
        # Кнопка отмены
        self.cancel_btn = ttk.Button(
            main_frame,
            text="Отмена",
            command=self.cancel_operation
        )
        self.cancel_btn.grid(row=7, column=0, columnspan=2, pady=10)
        self.cancel_btn.grid_remove()
        
        # Статус
        self.status_label = ttk.Label(
            main_frame,
            text="Выберите режим работы",
            font=("Arial", 10),
            foreground="#6c757d"
        )
        self.status_label.grid(row=8, column=0, columnspan=2, pady=10)
        
        # Настройка растягивания
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
    
    def setup_callbacks(self):
        """Настраивает колбэки"""
        # Для отправителя
        self.sender.progress_callback = self.update_progress
        self.sender.status_callback = self.update_status
        
        # Для получателя
        self.receiver.progress_callback = self.update_progress
        self.receiver.status_callback = self.update_status
        self.receiver.complete_callback = self.on_download_complete
    
    def start_sending_mode(self):
        """Включает режим отправки"""
        self.reset_ui()
        self.current_mode = 'send'
        
        # Показываем элементы для отправки
        self.drop_area.grid()
        self.send_btn.config(state='disabled')
        self.receive_btn.config(state='normal')
        
        self.update_status("Выберите файл для отправки")
    
    def start_receiving_mode(self):
        """Включает режим получения"""
        self.reset_ui()
        self.current_mode = 'receive'
        
        # Показываем элементы для получения
        self.code_frame.grid()
        self.send_btn.config(state='normal')
        self.receive_btn.config(state='disabled')
        
        self.update_status("Введите код отправителя")
    
    def browse_file(self, event=None):
        """Открывает диалог выбора файла"""
        filepath = filedialog.askopenfilename(
            title="Выберите файл для отправки",
            filetypes=[
                ("Все файлы", "*.*"),
                ("Изображения", "*.jpg *.jpeg *.png *.gif *.bmp"),
                ("Документы", "*.pdf *.doc *.docx *.txt"),
                ("Архивы", "*.zip *.rar *.7z")
            ]
        )
        
        if filepath:
            self.select_file(filepath)
    
    def select_file(self, filepath: str):
        """Обрабатывает выбранный файл"""
        self.selected_file = filepath
        
        # Обновляем отображение
        filename = Path(filepath).name
        filesize = file_utils.format_file_size(Path(filepath).stat().st_size)
        
        self.drop_area.config(
            text=f"✓ Файл выбран\n{filename}\n({filesize})",
            background="#d4edda",
            foreground="#155724"
        )
        
        self.file_info_label.config(text=f"Файл: {filename} ({filesize})")
        self.file_info_label.grid()
        
        # Подготавливаем файл
        success, result = self.sender.prepare_file(filepath)
        
        if success:
            code_display = code_generator.code_manager.format_code_display(result)
            self.code_label.config(text=code_display)
            self.code_display_frame.grid()
            
            self.update_status("Файл готов к отправке. Передайте код получателю.")
            
            # Запускаем сервер
            self.cancel_btn.grid()
            self.sender.start_server(on_complete=self.on_transfer_complete)
        else:
            messagebox.showerror("Ошибка", result)
            self.reset_ui()
    
    def start_receiving(self):
        """Начинает процесс получения"""
        code = self.code_entry.get().strip().upper().replace(" ", "")
        
        if not code:
            messagebox.showwarning("Внимание", "Введите код")
            return
        
        # Проверяем код
        if not code_generator.code_manager.validate_code(code):
            messagebox.showerror("Ошибка", "Неверный или истекший код")
            return
        
        # Отключаем элементы ввода
        self.code_entry.config(state='disabled')
        self.connect_btn.config(state='disabled')
        
        # Показываем прогресс
        self.progress_frame.grid()
        self.cancel_btn.grid()
        
        # Начинаем загрузку
        self.receiver.start_download(code)
    
    def update_progress(self, value: float):
        """Обновляет прогресс-бар"""
        self.progress_bar['value'] = value
        self.progress_percent.config(text=f"{value:.1f}%")
        
        if self.current_mode == 'send':
            self.progress_label.config(text="Отправка файла...")
        else:
            self.progress_label.config(text="Загрузка файла...")
    
    def update_status(self, message: str):
        """Обновляет статус"""
        self.status_label.config(text=message)
    
    def on_transfer_complete(self):
        """Вызывается при завершении передачи"""
        self.update_status("Передача завершена!")
        self.reset_ui()
    
    def on_download_complete(self, filepath: str):
        """Вызывается при завершении загрузки"""
        self.update_status("Загрузка завершена!")
        
        # Показываем сообщение
        filename = Path(filepath).name
        messagebox.showinfo(
            "Успешно",
            f"Файл успешно загружен:\n{filename}\n\n"
            f"Сохранен в: {filepath}"
        )
        
        # Открываем папку если нужно
        if config.Config.AUTO_OPEN_FOLDER:
            import os
            os.startfile(config.Config.DOWNLOADS_DIR)
        
        self.reset_ui()
    
    def cancel_operation(self):
        """Отменяет текущую операцию"""
        if self.current_mode == 'send':
            self.sender.stop()
        elif self.current_mode == 'receive':
            self.receiver.stop()
        
        self.update_status("Операция отменена")
        self.reset_ui()
    
    def reset_ui(self):
        """Сбрасывает UI к начальному состоянию"""
        # Скрываем все дополнительные элементы
        self.drop_area.grid_remove()
        self.drop_area.config(
            text="Перетащите файл сюда\nили нажмите для выбора",
            background="#f8f9fa",
            foreground="#6c757d"
        )
        
        self.file_info_label.grid_remove()
        self.code_frame.grid_remove()
        self.code_display_frame.grid_remove()
        self.progress_frame.grid_remove()
        self.cancel_btn.grid_remove()
        
        # Сбрасываем поля
        self.selected_file = None
        self.current_mode = None
        self.code_entry.delete(0, tk.END)
        self.code_entry.config(state='normal')
        self.connect_btn.config(state='normal')
        
        # Сбрасываем прогресс
        self.progress_bar['value'] = 0
        self.progress_percent.config(text="0%")
        self.progress_label.config(text="")
        
        # Активируем кнопки
        self.send_btn.config(state='normal')
        self.receive_btn.config(state='normal')
        
        self.update_status("Выберите режим работы")
    
    def run(self):
        """Запускает главный цикл"""
        self.root.mainloop()
