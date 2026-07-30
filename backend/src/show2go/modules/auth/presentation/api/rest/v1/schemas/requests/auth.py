"""Схемы запросов аутентификации."""

import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, EmailStr, model_validator


def validate_password_strength(password: str) -> None:
    """Проверяет надёжность пароля. Выбрасывает ValueError при нарушении."""
    if len(password) < 8:
        raise ValueError("Пароль должен содержать минимум 8 символов")
    if len(password) > 128:
        raise ValueError("Пароль не должен превышать 128 символов")
    if password.isdigit():
        raise ValueError("Пароль не может состоять только из цифр")
    if password.isalpha():
        raise ValueError("Пароль должен содержать хотя бы одну цифру или спецсимвол")


class RegisterRequest(BaseModel):
    """Данные для регистрации нового аккаунта."""

    first_name: str
    last_name: str
    username: str
    email: str
    gender: Literal["m", "w"]
    birth_date: date | None = None
    password: str
    password_confirm: str
    accepted_terms: bool = False
    accepted_privacy: bool = False

    @model_validator(mode="after")
    def validate_all(self) -> "RegisterRequest":
        """Валидирует все поля по порядку, выбрасывает первую найденную ошибку."""
        if not self.accepted_terms:
            raise ValueError("Необходимо принять пользовательское соглашение")
        if not self.accepted_privacy:
            raise ValueError("Необходимо принять политику конфиденциальности")

        first = self.first_name.strip()
        if not 1 <= len(first) <= 100:
            raise ValueError("Имя должно содержать от 1 до 100 символов")
        if not re.fullmatch(r"[a-zA-Zа-яА-ЯёЁ\s\-]+", first):
            raise ValueError("Имя может содержать только буквы, пробелы и дефис")

        last = self.last_name.strip()
        if not 1 <= len(last) <= 100:
            raise ValueError("Фамилия должна содержать от 1 до 100 символов")
        if not re.fullmatch(r"[a-zA-Zа-яА-ЯёЁ\s\-]+", last):
            raise ValueError("Фамилия может содержать только буквы, пробелы и дефис")

        username = self.username.strip()
        if not 5 <= len(username) <= 20:
            raise ValueError("Имя пользователя должно содержать от 5 до 20 символов")
        if username != username.lower():
            raise ValueError("Имя пользователя не может содержать заглавные буквы")
        if not re.fullmatch(r"[a-z0-9_]+", username):
            raise ValueError("Имя пользователя может содержать только строчные латинские буквы, цифры и _")
        if username.startswith("_") or username.endswith("_"):
            raise ValueError("Имя пользователя не может начинаться или заканчиваться на _")
        if "__" in username:
            raise ValueError("Имя пользователя не может содержать два подряд идущих _")

        email = self.email.strip()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise ValueError("Некорректный формат email")

        validate_password_strength(self.password)

        if self.password != self.password_confirm:
            raise ValueError("Пароли не совпадают")

        return self


class LoginRequest(BaseModel):
    """Данные для входа в систему."""

    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    """Данные для обновления access-токена."""

    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    """Данные для запроса сброса пароля."""

    email: EmailStr


class ResetPasswordRequest(BaseModel):
    """Данные для установки нового пароля."""

    token: str
    new_password: str

    @model_validator(mode="after")
    def validate_password(self) -> "ResetPasswordRequest":
        """Проверяет силу нового пароля."""
        validate_password_strength(self.new_password)
        return self


class VerifyEmailCodeRequest(BaseModel):
    """Данные для подтверждения email по коду."""

    email: EmailStr
    code: str


class ResendVerificationCodeRequest(BaseModel):
    """Данные для повторной отправки кода верификации."""

    email: EmailStr
