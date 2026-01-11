"""
Модуль для отправки файлов
"""
import socket
import threading
import time
from typing import Optional, Callable
from pathlib import Path

import config
from src.utils import network, file_utils, code_generator

class FileSender:
    """Класс для отправки файлов"""
    
    def __init__(self):
        self.server_socket: Optional[socket.socket] = None
        self.is_running = False
        self.current_file: Optional[str] = None
        self.code: Optional[str] = None
        self.port: int = config.Config.DEFAULT_PORT
        self.progress_callback: Optional[Callable] = None
        self.status_callback: Optional[Callable] = None
    
    def prepare_file(self, filepath: str) -> tuple:
        """
        Подготавливает файл к отправке
        
        Returns:
            (success, message_or_code)
        """
        # Проверяем файл
        is_valid, error = file_utils.validate_file(filepath)
        if not is_valid:
            return False, error
        
        self.current_file = filepath
        
        # Генерируем код
        self.code = code_generator.code_manager.generate_code()
        
        # Получаем свободный порт
        self.port = network.get_available_port(config.Config.DEFAULT_PORT)
        
        return True, self.code
    
    def start_server(self, on_complete: Callable = None):
        """Запускает сервер в отдельном потоке"""
        if not self.current_file or not self.code:
            if self.status_callback:
                self.status_callback("Ошибка: файл не выбран")
            return
        
        # Запускаем в отдельном потоке
        thread = threading.Thread(
            target=self._run_server,
            args=(on_complete,),
            daemon=True
        )
        thread.start()
        
        if self.status_callback:
            ip = network.get_local_ip()
            self.status_callback(f"Ожидание подключения...\nIP: {ip}:{self.port}\nКод: {self.code}")
    
    def _run_server(self, on_complete: Callable = None):
        """Основная логика сервера"""
        try:
            # Создаем серверный сокет
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind(('', self.port))
            self.server_socket.listen(1)
            self.server_socket.settimeout(config.Config.CONNECTION_TIMEOUT)
            
            self.is_running = True
            
            if self.status_callback:
                self.status_callback("Сервер запущен. Ожидание подключения...")
            
            # Ждем подключения
            conn, addr = self.server_socket.accept()
            
            if self.status_callback:
                self.status_callback(f"Подключился {addr[0]}")
            
            # Отправляем файл
            self._send_file(conn)
            
            # Закрываем соединение
            conn.close()
            
            if self.status_callback:
                self.status_callback("Файл успешно отправлен!")
            
        except socket.timeout:
            if self.status_callback:
                self.status_callback("Время ожидания истекло. Никто не подключился.")
        except Exception as e:
            if self.status_callback:
                self.status_callback(f"Ошибка: {str(e)}")
        finally:
            self._cleanup()
            if on_complete:
                on_complete()
    
    def _send_file(self, conn: socket.socket):
        """Отправляет файл через соединение"""
        try:
            # Получаем информацию о файле
            file_info = file_utils.get_file_info(self.current_file)
            
            # Отправляем метаданные
            if not network.send_file_metadata(conn, file_info):
                raise Exception("Не удалось отправить метаданные")
            
            # Отправляем файл по частям
            total_size = file_info['filesize']
            sent_bytes = 0
            
            with open(self.current_file, 'rb') as f:
                while chunk := f.read(config.Config.BUFFER_SIZE):
                    conn.sendall(chunk)
                    sent_bytes += len(chunk)
                    
                    # Обновляем прогресс
                    if self.progress_callback and total_size > 0:
                        progress = (sent_bytes / total_size) * 100
                        self.progress_callback(progress)
            
            # Отправляем маркер завершения
            conn.sendall(b'<TRANSFER_COMPLETE>')
            
        except Exception as e:
            raise Exception(f"Ошибка отправки файла: {str(e)}")
    
    def stop(self):
        """Останавливает сервер"""
        self.is_running = False
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass
        self._cleanup()
    
    def _cleanup(self):
        """Очистка ресурсов"""
        self.is_running = False
        self.server_socket = None
        code_generator.code_manager.mark_code_used(self.code)
    
    def get_connection_info(self) -> dict:
        """Получает информацию для подключения"""
        return {
            'code': self.code,
            'ip': network.get_local_ip(),
            'port': self.port,
            'file': Path(self.current_file).name if self.current_file else None,
            'file_size': file_utils.format_file_size(
                Path(self.current_file).stat().st_size
            ) if self.current_file else None
        }
