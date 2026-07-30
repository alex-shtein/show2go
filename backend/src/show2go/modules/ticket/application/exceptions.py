"""Исключения application-слоя ticket."""


class ApplicationError(Exception):
    """Базовый класс исключений приложения."""


class NotFoundError(ApplicationError):
    """Запрошенный ресурс не найден."""


class ConflictError(ApplicationError):
    """Конфликт данных (событие не опубликовано, слот недоступен и т.п.)."""
