"""Интеграционные тесты use cases профиля."""

from uuid import uuid4

import pytest

from show2go.modules.account.application.exceptions import AccountAlreadyExistsError, AccountNotFoundError
from show2go.modules.account.application.dtos.profile import CreateProfileDTO, UpdateProfileDTO
from show2go.modules.account.application.use_cases.profile import (
    CreateProfileUseCase,
    GetMeUseCase,
    UpdateMeUseCase,
)
from show2go.modules.account.domain.value_objects.enums import Gender


def make_create_dto(**overrides) -> CreateProfileDTO:
    """Возвращает валидный CreateProfileDTO с уникальными полями."""
    suffix = uuid4().hex[:8]
    defaults = dict(
        account_id=uuid4(),
        email=f"user_{suffix}@example.com",
        username=f"user_{suffix}",
        first_name="Иван",
        last_name="Иванов",
        gender=Gender.M,
        birth_date=None,
    )
    defaults.update(overrides)
    return CreateProfileDTO(**defaults)


async def test_create_profile(uow):
    """Создаёт профиль и проверяет, что он доступен через GetMeUseCase."""
    dto = make_create_dto()
    created = await CreateProfileUseCase(_uow=uow).execute(dto)

    fetched = await GetMeUseCase(_uow=uow).execute(dto.account_id)

    assert fetched.account_id == dto.account_id
    assert fetched.email == dto.email
    assert fetched.username == dto.username
    assert fetched.first_name == dto.first_name
    assert fetched.last_name == dto.last_name
    assert fetched.gender == dto.gender
    assert fetched.is_active is True
    assert fetched.is_banned is False


async def test_create_duplicate_profile(uow):
    """Повторное создание профиля с тем же account_id вызывает AccountAlreadyExistsError."""
    dto = make_create_dto()
    await CreateProfileUseCase(_uow=uow).execute(dto)

    with pytest.raises(AccountAlreadyExistsError):
        await CreateProfileUseCase(_uow=uow).execute(dto)


async def test_create_duplicate_username(uow):
    """Создание профиля с занятым username вызывает AccountAlreadyExistsError."""
    username = f"shared_{uuid4().hex[:8]}"
    dto1 = make_create_dto(username=username)
    dto2 = make_create_dto(username=username)

    await CreateProfileUseCase(_uow=uow).execute(dto1)

    with pytest.raises(AccountAlreadyExistsError):
        await CreateProfileUseCase(_uow=uow).execute(dto2)


async def test_get_nonexistent_profile(uow):
    """Запрос несуществующего профиля вызывает AccountNotFoundError."""
    with pytest.raises(AccountNotFoundError):
        await GetMeUseCase(_uow=uow).execute(uuid4())


async def test_update_profile(uow):
    """Обновляет bio и location, затем проверяет через GetMeUseCase."""
    dto = make_create_dto()
    await CreateProfileUseCase(_uow=uow).execute(dto)

    update_dto = UpdateProfileDTO(bio="Новое описание", location="Москва")
    await UpdateMeUseCase(_uow=uow).execute(dto.account_id, update_dto)

    fetched = await GetMeUseCase(_uow=uow).execute(dto.account_id)
    assert fetched.bio == "Новое описание"
    assert fetched.location == "Москва"
    # Остальные поля не изменились
    assert fetched.first_name == dto.first_name
    assert fetched.last_name == dto.last_name
