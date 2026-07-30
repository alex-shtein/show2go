"""Интеграционные тесты репозиториев finance-service."""

from decimal import Decimal
from uuid import uuid4

from show2go.modules.finance.domain.entities.transaction import TransactionEntity
from show2go.modules.finance.domain.value_objects.enums import CurrencyType, DirectionType, TransactionType


# ─── Фабрики ─────────────────────────────────────────────────────────────────

def make_transaction(
    account_id=None,
    amount=Decimal("100.00"),
    tx_type=TransactionType.PURCHASE,
    currency=CurrencyType.RUB,
    direction=DirectionType.DEBIT,
    reference_id=None,
) -> TransactionEntity:
    return TransactionEntity(
        id=uuid4(),
        account_id=account_id or uuid4(),
        type=tx_type,
        amount=amount,
        currency=currency,
        direction=direction,
        description="Тестовая транзакция",
        reference_id=reference_id,
    )


# ─── TransactionRepository ───────────────────────────────────────────────────

async def test_save_and_get_by_account(uow):
    account_id = uuid4()
    tx = make_transaction(account_id=account_id)

    async with uow:
        await uow.transactions.save(tx)
        await uow.commit()

    async with uow:
        result = await uow.transactions.get_by_account(account_id)

    assert len(result) == 1
    assert result[0].id == tx.id
    assert result[0].account_id == account_id
    assert result[0].amount == tx.amount


async def test_get_by_account_returns_only_own(uow):
    account_id = uuid4()
    tx_own = make_transaction(account_id=account_id)
    tx_other = make_transaction()

    async with uow:
        await uow.transactions.save(tx_own)
        await uow.transactions.save(tx_other)
        await uow.commit()

    async with uow:
        result = await uow.transactions.get_by_account(account_id)

    assert len(result) == 1
    assert result[0].id == tx_own.id


async def test_get_by_account_empty(uow):
    async with uow:
        result = await uow.transactions.get_by_account(uuid4())
    assert result == []


async def test_get_by_account_pagination(uow):
    account_id = uuid4()

    async with uow:
        for _ in range(5):
            await uow.transactions.save(make_transaction(account_id=account_id))
        await uow.commit()

    async with uow:
        page1 = await uow.transactions.get_by_account(account_id, limit=3, offset=0)
        page2 = await uow.transactions.get_by_account(account_id, limit=3, offset=3)

    assert len(page1) == 3
    assert len(page2) == 2
    # нет пересечений
    ids1 = {t.id for t in page1}
    ids2 = {t.id for t in page2}
    assert ids1.isdisjoint(ids2)


async def test_transaction_preserves_fields(uow):
    account_id = uuid4()
    reference_id = uuid4()
    tx = make_transaction(
        account_id=account_id,
        amount=Decimal("999.99"),
        tx_type=TransactionType.REFUND,
        currency=CurrencyType.SHOWCASH,
        direction=DirectionType.CREDIT,
        reference_id=reference_id,
    )

    async with uow:
        await uow.transactions.save(tx)
        await uow.commit()

    async with uow:
        result = await uow.transactions.get_by_account(account_id)

    found = result[0]
    assert found.amount == Decimal("999.99")
    assert found.type == TransactionType.REFUND
    assert found.currency == CurrencyType.SHOWCASH
    assert found.direction == DirectionType.CREDIT
    assert found.reference_id == reference_id
