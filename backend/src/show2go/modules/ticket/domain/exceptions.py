"""Доменные исключения ticket-service."""


class TicketAlreadyUsedError(Exception):
    """Билет уже был использован."""


class TicketRefundedError(Exception):
    """Билет возвращён и недействителен."""


class RefundRequestResolvedError(Exception):
    """Заявка на возврат уже рассмотрена."""


class TicketWrongEventError(Exception):
    """Билет не относится к данному событию."""


class ScannerLinkAlreadyActivatedError(Exception):
    """Ссылка уже была активирована другим пользователем."""


class ScannerLinkExpiredError(Exception):
    """Сессия сканера истекла."""


class ScannerSessionInactiveError(Exception):
    """Сессия сканера не активна или истекла."""
