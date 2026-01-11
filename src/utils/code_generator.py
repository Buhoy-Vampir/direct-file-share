"""
Генератор кодов для идентификации сессий
"""
import random
import string
from datetime import datetime, timedelta
from typing import Dict, Optional
import config

class CodeManager:
    """Управление кодами сессий"""
    
    def __init__(self):
        self.active_codes: Dict[str, dict] = {}
    
    def generate_code(self, length: int = None) -> str:
        """
        Генерация случайного кода
        
        Args:
            length: Длина кода (по умолчанию из конфига)
        
        Returns:
            Строка с кодом (формат: ABC123)
        """
        if length is None:
            length = config.Config.CODE_LENGTH
        
        # Используем только заглавные буквы и цифры (исключаем похожие символы)
        characters = string.ascii_uppercase.replace('O', '').replace('I', '') + \
                    string.digits.replace('0', '').replace('1', '')
        
        code = ''.join(random.choice(characters) for _ in range(length))
        
        # Сохраняем информацию о коде
        self.active_codes[code] = {
            'created': datetime.now(),
            'expires': datetime.now() + timedelta(minutes=100),
            'used': False
        }
        
        # Очистка старых кодов
        self._cleanup_expired()
        
        return code
    
    def validate_code(self, code: str) -> bool:
        """
        Проверяет валидность кода
        
        Returns:
            True если код валиден и не истек
        """
        self._cleanup_expired()
        
        if code not in self.active_codes:
            return False
        
        code_info = self.active_codes[code]
        
        # Проверяем не истек ли код
        if datetime.now() > code_info['expires']:
            self.active_codes.pop(code, None)
            return False
        
        # Проверяем не использован ли уже код
        if code_info['used']:
            return False
        
        return True
    
    def mark_code_used(self, code: str):
        """Помечает код как использованный"""
        if code in self.active_codes:
            self.active_codes[code]['used'] = True
    
    def get_code_info(self, code: str) -> Optional[dict]:
        """Получает информацию о коде"""
        return self.active_codes.get(code)
    
    def _cleanup_expired(self):
        """Очищает истекшие коды"""
        now = datetime.now()
        expired_codes = [
            code for code, info in self.active_codes.items()
            if now > info['expires']
        ]
        
        for code in expired_codes:
            self.active_codes.pop(code, None)
    
    def format_code_display(self, code: str) -> str:
        """Форматирует код для отображения (с пробелами)"""
        if len(code) <= 3:
            return code
        
        # Для 6-значных кодов: ABC 123
        if len(code) == 6:
            return f"{code[:3]} {code[3:]}"
        
        # Для других длин - просто возвращаем как есть
        return code

# Глобальный экземпляр менеджера кодов
code_manager = CodeManager()
