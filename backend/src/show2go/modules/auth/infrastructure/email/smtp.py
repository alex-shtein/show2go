"""SMTP-транспорт писем — прод-реализация EmailServiceProtocol.

Контент писем — в `templates.py` (карточная HTML-вёрстка + plain-фолбэк);
здесь только транспорт: multipart/alternative (text + html) через aiosmtplib (TLS).
"""

from dataclasses import dataclass
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import final

import aiosmtplib
import structlog

from show2go.modules.auth.infrastructure.email.templates import (
    already_registered_email,
    organizer_request_approved_email,
    organizer_request_rejected_email,
    password_reset_email,
    refund_confirmed_email,
    refund_rejected_email,
    verification_email,
)
from show2go.modules.auth.infrastructure.exceptions import EmailDeliveryError

logger = structlog.get_logger(__name__)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class SmtpEmailService:
    """Отправляет письма через SMTP."""

    _host: str
    _port: int
    _username: str
    _password: str
    _sender_email: str
    _sender_name: str
    _base_url: str

    async def send_verification_email(self, to: str, code: str) -> None:
        """Отправляет письмо с 6-значным кодом подтверждения email."""
        await self._send(to, *verification_email(code))
        logger.info("verification_email_sent", to=to)

    async def send_already_registered_email(self, to: str) -> None:
        """Отправляет письмо, если на этот email пытались зарегистрироваться повторно."""
        await self._send(to, *already_registered_email(self._base_url))
        logger.info("already_registered_email_sent", to=to)

    async def send_password_reset_email(self, to: str, token: str) -> None:
        """Отправляет письмо со ссылкой сброса пароля."""
        await self._send(to, *password_reset_email(self._base_url, token))
        logger.info("password_reset_email_sent", to=to)

    async def send_organizer_request_approved_email(self, to: str, brand_name: str) -> None:
        """Отправляет письмо об одобрении заявки организатора."""
        await self._send(to, *organizer_request_approved_email(brand_name))
        logger.info("organizer_approved_email_sent", to=to)

    async def send_organizer_request_rejected_email(self, to: str, comment: str | None) -> None:
        """Отправляет письмо об отклонении заявки организатора."""
        await self._send(to, *organizer_request_rejected_email(comment))
        logger.info("organizer_rejected_email_sent", to=to)

    async def send_refund_confirmed_email(
        self, to: str, event_title: str | None, amount_rub: str, comment: str | None = None
    ) -> None:
        """Отправляет письмо о подтверждении возврата."""
        await self._send(to, *refund_confirmed_email(event_title, amount_rub, comment))
        logger.info("refund_confirmed_email_sent", to=to)

    async def send_refund_rejected_email(
        self, to: str, event_title: str | None, comment: str | None
    ) -> None:
        """Отправляет письмо об отклонении заявки на возврат."""
        await self._send(to, *refund_rejected_email(event_title, comment))
        logger.info("refund_rejected_email_sent", to=to)

    async def _send(self, to: str, subject: str, text: str, html: str) -> None:
        """Отправляет multipart-письмо (plain-фолбэк + HTML) через SMTP."""
        message = MIMEMultipart("alternative")
        message["From"] = f"{self._sender_name} <{self._sender_email}>"
        message["To"] = to
        message["Subject"] = subject
        message.attach(MIMEText(text, "plain", "utf-8"))
        message.attach(MIMEText(html, "html", "utf-8"))
        try:
            await aiosmtplib.send(
                message,
                hostname=self._host,
                port=self._port,
                username=self._username,
                password=self._password,
                use_tls=True,
            )
        except aiosmtplib.SMTPException as exc:
            logger.error("email_send_failed", to=to, error=str(exc))
            raise EmailDeliveryError(f"Не удалось отправить письмо на {to}") from exc
