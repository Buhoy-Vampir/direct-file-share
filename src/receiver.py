"""
Модуль для получения файлов
"""
import socket
import threading
import time
from typing import Optional, Callable
from pathlib import Path

import config
from src.utils import network, file_utils, code_generator

class FileReceiver:
    """Класс для получения файлов"""
    
    def __init__(self):
        self.client_socket: Optional[socket.socket] = None
        self.is_connected = False
        self.is_downloading = False
        self.progress_callback: Optional[Callable] = None
        self.status_callback: Optional[Callable] = None
        self.complete_callback: Optional[Callable] = None
    
    def connect_to_sender(self, code: str, host: str = None, 
                         port: int = config.Config.DEFAULT_PORT) -> bool:
        """
        Подключается к отправителю по коду
        
        Returns:
            True если подключение успешно
        """
        # Проверяем код
        if not code_generator.code_manager.validate_code(code):
            if self.status_callback:
                self.status_callback("Неверный или истекший код")
            return False
        
        # Если хост не указан, используем локальный
        if host is None:
            host = network.get_local_ip()
        
        # Тестируем подключение
        if self.status_callback:
            self.status_callback(f"Подключение к {host}:{port}...")
        
        if not network.test_connection(host, port):
            if self.status_callback:
                self.status_callback("Не удалось подключиться")
            return False
        
        return True
    
    def start_download(self, code: str, host: str = None, 
                      port: int = config.Config.DEFAULT_PORT):
        """Начинает загрузку в отдельном потоке"""
        thread = threading.Thread(
            target=self._download_file,
            args=(code, host, port),
            daemon=True
        )
        thread.start()
    
    def _download_file(self, code: str, host: str = None, port: int = None):
        """Основная логика загрузки файла"""
        try:
            self.is_downloading = True
            
            if self.status_callback:
                self.status_callback("Подключение...")
            
            # Создаем клиентский сокет
            self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client_socket.settimeout(config.Config.CONNECTION_TIMEOUT)
            
            if host is None:
                host = network.get_local_ip()
            if port is None:
                port = config.Config.DEFAULT_PORT
            
            # Подключаемся
            self.client_socket.connect((host, port))
            self.is_connected = True
            
            if self.status_callback:
                self.status_callback("Подключено. Получение информации о файле...")
            
            # Получаем метаданные
            metadata = network.receive_file_metadata(self.client_socket)
            if not metadata:
                raise Exception("Не удалось получить информацию о файле")
            
            # Информация о файле
            filename = metadata.get('filename', 'unknown_file')
            filesize = metadata.get('filesize', 0)
            
            if self.status_callback:
                size_str = file_utils.format_file_size(filesize)
                self.status_callback(f"Загрузка: {filename} ({size_str})")
            
            # Создаем путь для сохранения
            save_path = config.Config.DOWNLOADS_DIR / filename
            
            # Если файл уже существует, добавляем номер
            counter = 1
            original_name = save_path.stem
            original_ext = save_path.suffix
            
            while save_path.exists():
                save_path = config.Config.DOWNLOADS_DIR / f"{original_name}_{counter}{original_ext}"
                counter += 1
            
            # Загружаем файл
            received_bytes = 0
            with open(save_path, 'wb') as f:
                while received_bytes < filesize:
                    try:
                        chunk = self.client_socket.recv(config.Config.BUFFER_SIZE)
                        if not chunk:
                            break
                        
                        # Проверяем маркер завершения
                        if b'<TRANSFER_COMPLETE>' in chunk:
                            chunk = chunk.replace(b'<TRANSFER_COMPLETE>', b'')
                            f.write(chunk)
                            received_bytes += len(chunk)
                            break
                        
                        f.write(chunk)
                        received_bytes += len(chunk)
                        
                        # Обновляем прогресс
                        if self.progress_callback and filesize > 0:
                            progress = (received_bytes / filesize) * 100
                            self.progress_callback(progress)
                            
                    except socket.timeout:
                        raise Exception("Таймаут при загрузке")
            
            # Проверяем целостность файла
            if received_bytes != filesize:
                raise Exception(f"Файл загружен не полностью. "
                              f"Получено: {received_bytes}, Ожидалось: {filesize}")
            
            # Проверяем хеш если есть
            if 'md5' in metadata:
                calculated_hash = file_utils.calculate_file_hash(str(save_path))
                if calculated_hash != metadata['md5']:
                    raise Exception("Ошибка целостности файла: хеши не совпадают")
            
            if self.status_callback:
                self.status_callback("Файл успешно загружен!")
            
            # Вызываем колбэк завершения
            if self.complete_callback:
                self.complete_callback(str(save_path))
            
            # Помечаем код как использованный
            code_generator.code_manager.mark_code_used(code)
            
        except Exception as e:
            if self.status_callback:
                self.status_callback(f"Ошибка: {str(e)}")
        finally:
            self._cleanup()
    
    def stop(self):
        """Останавливает загрузку"""
        self.is_downloading = False
        if self.client_socket:
            try:
                self.client_socket.close()
            except:
                pass
        self._cleanup()
    
    def _cleanup(self):
        """Очистка ресурсов"""
        self.is_connected = False
        self.is_downloading = False
        self.client_socket = None
    
    def get_download_folder(self) -> str:
        """Получает путь к папке загрузок"""
        return str(config.Config.DOWNLOADS_DIR)
