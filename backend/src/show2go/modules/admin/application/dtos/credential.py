"""DTO учётных данных для admin (узкая выборка полей auth.Credential на границе модулей)."""

from dataclasses import dataclass
from typing import final
from uuid import UUID


@final
@dataclass
class CredentialDTO:
    id: UUID
    email: str
    role: str
    is_organizer: bool = False
