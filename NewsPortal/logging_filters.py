"""
Фильтры для системы логирования Django
"""
import logging
from django.conf import settings


class DebugFilter(logging.Filter):
    """
    Фильтр для вывода сообщений только при DEBUG = True
    """
    def filter(self, record):
        return settings.DEBUG


class ProductionFilter(logging.Filter):
    """
    Фильтр для вывода сообщений только при DEBUG = False
    """
    def filter(self, record):
        return not settings.DEBUG


class RequireDebugFalse(logging.Filter):
    """
    Фильтр Django для production режима
    """
    def filter(self, record):
        return not settings.DEBUG


class RequireDebugTrue(logging.Filter):
    """
    Фильтр Django для debug режима
    """
    def filter(self, record):
        return settings.DEBUG