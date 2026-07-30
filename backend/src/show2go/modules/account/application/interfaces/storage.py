"""Протокол хранилища файлов."""

from typing import Protocol


class StorageProtocol(Protocol):
    """Абстракция хранилища — локальный диск или S3."""

    async def save(self, data: bytes, path: str) -> str:
        """Сохраняет файл и возвращает публичный URL."""
        ...

    async def delete(self, path: str) -> None:
        """Удаляет файл по пути."""
        ...
