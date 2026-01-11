"""
Утилиты для работы с файлами
"""
import os
import hashlib
import zipfile
from pathlib import Path
from typing import Optional, Tuple
import config

def calculate_file_hash(filepath: str, algorithm: str = 'md5') -> str:
    """
    Вычисляет хеш файла
    
    Args:
        filepath: Путь к файлу
        algorithm: Алгоритм хеширования (md5, sha1, sha256)
    
    Returns:
        Хеш-сумма в hex формате
    """
    hash_func = getattr(hashlib, algorithm)()
    
    with open(filepath, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_func.update(chunk)
    
    return hash_func.hexdigest()

def get_file_info(filepath: str) -> dict:
    """
    Получает информацию о файле
    
    Returns:
        Словарь с информацией о файле
    """
    path = Path(filepath)
    
    return {
        'filename': path.name,
        'filesize': path.stat().st_size,
        'filepath': str(path.absolute()),
        'extension': path.suffix.lower(),
        'created': path.stat().st_ctime,
        'modified': path.stat().st_mtime,
        'md5': calculate_file_hash(filepath, 'md5')
    }

def validate_file(filepath: str) -> Tuple[bool, str]:
    """
    Проверяет файл на корректность
    
    Returns:
        (is_valid, error_message)
    """
    try:
        # Проверка существования
        if not os.path.exists(filepath):
            return False, "Файл не существует"
        
        # Проверка размера
        filesize = os.path.getsize(filepath)
        if filesize > config.Config.MAX_FILE_SIZE:
            max_mb = config.Config.MAX_FILE_SIZE // (1024 * 1024)
            return False, f"Файл слишком большой (максимум {max_mb}MB)"
        
        # Проверка доступности для чтения
        if not os.access(filepath, os.R_OK):
            return False, "Нет прав на чтение файла"
        
        return True, ""
        
    except Exception as e:
        return False, f"Ошибка проверки файла: {str(e)}"

def format_file_size(bytes_size: int) -> str:
    """
    Форматирует размер файла в читаемый вид
    """
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.1f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.1f} TB"

def create_zip_from_folder(folder_path: str) -> Optional[str]:
    """
    Создает ZIP архив из папки
    
    Returns:
        Путь к созданному ZIP файлу или None при ошибке
    """
    try:
        folder = Path(folder_path)
        if not folder.is_dir():
            return None
        
        zip_path = config.Config.DOWNLOADS_DIR / f"{folder.name}.zip"
        
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for file in folder.rglob('*'):
                if file.is_file():
                    arcname = file.relative_to(folder)
                    zipf.write(file, arcname)
        
        return str(zip_path)
        
    except Exception as e:
        print(f"Ошибка создания ZIP: {e}")
        return None
