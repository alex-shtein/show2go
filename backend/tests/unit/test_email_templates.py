"""Шаблоны писем: subject/plain/html согласованы, ключевой контент на месте."""

from show2go.modules.auth.infrastructure.email.templates import (
    already_registered_email,
    organizer_request_approved_email,
    organizer_request_rejected_email,
    password_reset_email,
    verification_email,
)


def test_verification_carries_code_in_both_parts() -> None:
    subject, text, html = verification_email("123456")
    assert "Show2Go" in subject
    assert "123456" in text and "123456" in html
    assert "<html" in html and "</html>" in html


def test_password_reset_link_with_token() -> None:
    _, text, html = password_reset_email("https://show2go.ru", "tok-42")
    link = "https://show2go.ru/auth/reset-password?token=tok-42"
    assert link in text and link in html


def test_already_registered_points_to_login() -> None:
    _, text, html = already_registered_email("https://show2go.ru")
    assert "https://show2go.ru/auth/login" in text and "https://show2go.ru/auth/login" in html


def test_organizer_approved_carries_brand() -> None:
    subject, text, html = organizer_request_approved_email("Рок-Промо")
    assert "одобрена" in subject
    assert "Рок-Промо" in text and "Рок-Промо" in html


def test_organizer_rejected_with_and_without_comment() -> None:
    _, text_with, html_with = organizer_request_rejected_email("нет ИНН")
    _, text_without, html_without = organizer_request_rejected_email(None)
    assert "нет ИНН" in text_with and "нет ИНН" in html_with
    assert "Причина" not in text_without and "Причина" not in html_without
