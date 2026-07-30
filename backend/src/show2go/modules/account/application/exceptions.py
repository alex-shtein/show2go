"""Исключения application-слоя account."""


class ApplicationError(Exception):
    """Базовый класс исключений приложения."""


class NotFoundError(ApplicationError):
    """Запрошенный ресурс не найден."""


class AccountNotFoundError(NotFoundError):
    """Аккаунт не найден."""


class AccountAlreadyExistsError(ApplicationError):
    """Аккаунт с таким email или username уже зарегистрирован."""


class ValidationError(ApplicationError):
    """Входные данные не прошли бизнес-валидацию."""


class InsufficientFundsError(ApplicationError):
    """Недостаточно средств на балансе."""
