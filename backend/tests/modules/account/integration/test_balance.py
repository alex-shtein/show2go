"""Интеграционные тесты use cases баланса ShowCash."""

from decimal import Decimal
from uuid import uuid4

import pytest

from show2go.modules.account.application.exceptions import InsufficientFundsError
from show2go.modules.account.application.dtos.profile import CreateProfileDTO
from show2go.modules.account.application.use_cases.profile import (
    CreateProfileUseCase,
    CreditBalanceUseCase,
    DeductBalanceUseCase,
    GetMeUseCase,
)
from show2go.modules.account.domain.value_objects.enums import Gender


async def _create_profile(uow) -> CreateProfileDTO:
    """Вспомогательная функция: создаёт профиль и возвращает DTO с которым создан."""
    suffix = uuid4().hex[:8]
    dto = CreateProfileDTO(
        account_id=uuid4(),
        email=f"balance_{suffix}@example.com",
        username=f"bal_{suffix}",
        first_name="Тест",
        last_name="Баланс",
        gender=Gender.W,
        birth_date=None,
    )
    await CreateProfileUseCase(_uow=uow).execute(dto)
    return dto


async def test_credit_showcash(uow):
    """Зачисление showcash отражается в БД."""
    dto = await _create_profile(uow)

    await CreditBalanceUseCase(_uow=uow).execute(
        account_id=dto.account_id,
        amount=Decimal("200"),
    )

    fetched = await GetMeUseCase(_uow=uow).execute(dto.account_id)
    assert fetched.showcash_balance == Decimal("200")


async def test_credit_multiple_times(uow):
    """Два последовательных зачисления корректно суммируются (проверяет commit)."""
    dto = await _create_profile(uow)

    await CreditBalanceUseCase(_uow=uow).execute(
        account_id=dto.account_id,
        amount=Decimal("100"),
    )
    await CreditBalanceUseCase(_uow=uow).execute(
        account_id=dto.account_id,
        amount=Decimal("200"),
    )

    fetched = await GetMeUseCase(_uow=uow).execute(dto.account_id)
    assert fetched.showcash_balance == Decimal("300")


async def test_deduct_showcash(uow):
    """Списание showcash уменьшает баланс на правильную сумму."""
    dto = await _create_profile(uow)

    await CreditBalanceUseCase(_uow=uow).execute(
        account_id=dto.account_id,
        amount=Decimal("1000"),
    )
    await DeductBalanceUseCase(_uow=uow).execute(
        account_id=dto.account_id,
        amount=Decimal("400"),
    )

    fetched = await GetMeUseCase(_uow=uow).execute(dto.account_id)
    assert fetched.showcash_balance == Decimal("600")


async def test_deduct_insufficient_funds(uow):
    """Попытка списать больше, чем есть на балансе, вызывает InsufficientFundsError и не меняет баланс."""
    dto = await _create_profile(uow)

    await CreditBalanceUseCase(_uow=uow).execute(
        account_id=dto.account_id,
        amount=Decimal("100"),
    )

    with pytest.raises(InsufficientFundsError):
        await DeductBalanceUseCase(_uow=uow).execute(
            account_id=dto.account_id,
            amount=Decimal("500"),
        )

    # Баланс не изменился
    fetched = await GetMeUseCase(_uow=uow).execute(dto.account_id)
    assert fetched.showcash_balance == Decimal("100")


async def test_deduct_exact_balance(uow):
    """Списание точно равное балансу обнуляет его."""
    dto = await _create_profile(uow)

    await CreditBalanceUseCase(_uow=uow).execute(
        account_id=dto.account_id,
        amount=Decimal("300"),
    )
    await DeductBalanceUseCase(_uow=uow).execute(
        account_id=dto.account_id,
        amount=Decimal("300"),
    )

    fetched = await GetMeUseCase(_uow=uow).execute(dto.account_id)
    assert fetched.showcash_balance == Decimal("0")


async def test_credit_idempotent_by_transaction_id(uow):
    """Повторное зачисление с тем же transaction_id не удваивает баланс."""
    dto = await _create_profile(uow)
    tx_id = uuid4()

    await CreditBalanceUseCase(_uow=uow).execute(
        account_id=dto.account_id,
        amount=Decimal("150"),
        transaction_id=tx_id,
    )
    await CreditBalanceUseCase(_uow=uow).execute(
        account_id=dto.account_id,
        amount=Decimal("150"),
        transaction_id=tx_id,
    )

    fetched = await GetMeUseCase(_uow=uow).execute(dto.account_id)
    assert fetched.showcash_balance == Decimal("150")
