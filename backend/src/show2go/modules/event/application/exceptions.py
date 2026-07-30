"""Исключения application-слоя event."""


class ApplicationError(Exception):
    """Базовый класс исключений приложения."""


class NotFoundError(ApplicationError):
    """Запрошенный ресурс не найден."""


class ConflictError(ApplicationError):
    """Конфликт данных (тариф закрыт/распродан и т.п.)."""
