"""Локальное дисковое хранилище файлов."""

import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import final


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class LocalStorage:
    """Сохраняет файлы на локальный диск и возвращает публичный URL."""

    _media_root: Path
    _base_url: str

    async def save(self, data: bytes, path: str) -> str:
        """Сохраняет байты по пути относительно media_root и возвращает URL."""
        full_path = self._media_root / path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        await asyncio.to_thread(full_path.write_bytes, data)
        return f"{self._base_url.rstrip('/')}/{path}"

    async def delete(self, path: str) -> None:
        """Удаляет файл по пути. Игнорирует отсутствие файла."""
        full_path = self._media_root / path
        await asyncio.to_thread(_unlink_if_exists, full_path)


def _unlink_if_exists(path: Path) -> None:
    try:
        path.unlink()
    except FileNotFoundError:
        pass
