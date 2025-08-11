"""
Кастомные форматтеры для системы логирования Django
"""
import logging


class ConsoleErrorFormatter(logging.Formatter):
    """
    Форматтер для консольного вывода ERROR и CRITICAL сообщений с exc_info
    """
    def format(self, record):
        # Базовое форматирование
        formatted = super().format(record)
        
        # Добавляем стек ошибки для ERROR и CRITICAL
        if record.levelno >= logging.ERROR and record.exc_info:
            formatted += '\n' + self.formatException(record.exc_info)
            
        return formatted


class ErrorFileFormatter(logging.Formatter):
    """
    Форматтер для файла errors.log с exc_info
    """
    def format(self, record):
        # Базовое форматирование
        formatted = super().format(record)
        
        # Добавляем стек ошибки
        if record.exc_info:
            formatted += '\n' + self.formatException(record.exc_info)
            
        return formatted