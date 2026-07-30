"""Исключения инфраструктурного слоя auth-service."""


class InfrastructureError(Exception):
    """Базовый класс инфраструктурных ошибок."""


class RepositoryError(InfrastructureError):
    """Непредвиденная ошибка репозитория."""


class AccountServiceError(InfrastructureError):
    """account-service недоступен или вернул ошибку."""


class EmailDeliveryError(InfrastructureError):
    """Отправка письма через SMTP завершилась ошибкой."""
