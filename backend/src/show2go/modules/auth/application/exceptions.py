"""Исключения application-слоя auth-service."""


class ApplicationError(Exception):
    """Базовый класс исключений приложения."""


class AccountNotFoundError(ApplicationError):
    """Учётные данные не найдены."""


class AccountAlreadyExistsError(ApplicationError):
    """Аккаунт с таким email уже зарегистрирован."""


class InvalidCredentialsError(ApplicationError):
    """Неверный email или пароль."""


class AccountBannedError(ApplicationError):
    """Аккаунт заблокирован."""


class EmailTokenInvalidError(ApplicationError):
    """Токен верификации или сброса пароля недействителен или истёк."""


class UsernameTakenError(ApplicationError):
    """Имя пользователя уже занято."""
