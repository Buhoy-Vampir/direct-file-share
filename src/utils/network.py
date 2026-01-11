"""
Утилиты для сетевого взаимодействия
"""
import socket
import json
from typing import Optional, Tuple
import config

def get_local_ip() -> str:
    """
    Получает локальный IP адрес
    
    Returns:
        Локальный IP адрес или '127.0.0.1' при ошибке
    """
    try:
        # Создаем временное соединение чтобы узнать свой IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))  # Google DNS
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"

def get_available_port(start_port: int = 8888, max_attempts: int = 50) -> int:
    """
    Ищет свободный порт
    
    Returns:
        Номер свободного порта
    """
    for port in range(start_port, start_port + max_attempts):
        try:
            # Пробуем создать сокет на этом порту
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(('', port))
            sock.close()
            return port
        except OSError:
            continue
    
    # Если не нашли свободный порт, используем 0 (система выберет сама)
    return 0

def send_file_metadata(conn: socket.socket, metadata: dict) -> bool:
    """
    Отправляет метаданные файла через соединение
    
    Returns:
        True если успешно, False если ошибка
    """
    try:
        # Сериализуем метаданные в JSON
        metadata_json = json.dumps(metadata)
        
        # Отправляем с маркером конца
        conn.sendall(metadata_json.encode('utf-8') + b'<METADATA_END>')
        return True
        
    except Exception as e:
        print(f"Ошибка отправки метаданных: {e}")
        return False

def receive_file_metadata(conn: socket.socket, timeout: int = 10) -> Optional[dict]:
    """
    Принимает метаданные файла из соединения
    
    Returns:
        Словарь с метаданными или None при ошибке
    """
    try:
        conn.settimeout(timeout)
        
        # Читаем данные пока не найдем маркер конца
        data = b""
        while True:
            chunk = conn.recv(1024)
            if not chunk:
                return None
            
            data += chunk
            if b'<METADATA_END>' in data:
                break
        
        # Извлекаем JSON до маркера
        json_data = data.split(b'<METADATA_END>')[0]
        metadata = json.loads(json_data.decode('utf-8'))
        return metadata
        
    except (socket.timeout, json.JSONDecodeError) as e:
        print(f"Ошибка получения метаданных: {e}")
        return None
    finally:
        conn.settimeout(None)

def test_connection(host: str, port: int) -> bool:
    """
    Тестирует подключение к хосту
    
    Returns:
        True если подключение успешно, False если нет
    """
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except:
        return False
