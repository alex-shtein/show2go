"""Исключения application-слоя admin."""


class ApplicationError(Exception):
    """Базовый класс исключений приложения."""


class NotFoundError(ApplicationError):
    """Запрошенный ресурс не найден."""


class ConflictError(ApplicationError):
    """Конфликт данных (заявка уже существует/рассмотрена и т.п.)."""


class ValidationError(ApplicationError):
    """Входные данные не прошли бизнес-валидацию."""
