"""Исключения инфраструктурного слоя finance."""


class InfrastructureError(Exception):
    """Базовый класс инфраструктурных ошибок."""


class PaymentGatewayError(InfrastructureError):
    """Внешний платёжный шлюз вернул ошибку."""
