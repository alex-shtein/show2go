"""OrganizerEntity: инварианты платёжных реквизитов (этап В)."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from show2go.modules.account.domain.entities.organizer import OrganizerEntity
from show2go.modules.account.domain.exceptions import DomainValidationError


def make_organizer(**kwargs) -> OrganizerEntity:
    now = datetime.now(UTC)
    base = {
        "id": uuid4(),
        "account_id": uuid4(),
        "brand_name": "МойБренд",
        "created_at": now,
        "updated_at": now,
    }
    return OrganizerEntity(**{**base, **kwargs})


def test_requisites_are_optional() -> None:
    """Организаторы, заведённые до появления реквизитов, остаются валидными."""
    organizer = make_organizer()
    assert organizer.settlement_account is None
    assert organizer.has_payout_requisites is False


def test_valid_requisites_accepted() -> None:
    organizer = make_organizer(
        legal_name="ООО «МойБренд»",
        kpp="770101001",
        settlement_account="40702810900000012345",
        bik="044525225",
        bank_name="ПАО Сбербанк",
    )
    assert organizer.has_payout_requisites is True


def test_ip_without_kpp_is_valid() -> None:
    """У ИП/самозанятого КПП нет — это не ошибка."""
    organizer = make_organizer(
        legal_name="ИП Иванов И.И.",
        settlement_account="40802810900000099999",
        bik="044525225",
        bank_name="АО Альфа-Банк",
    )
    assert organizer.kpp is None
    assert organizer.has_payout_requisites is True


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("bik", "12345"),                     # короче 9
        ("bik", "04452522x"),                 # не цифры
        ("kpp", "7701010011"),                # длиннее 9
        ("settlement_account", "407028109"),  # короче 20
        ("settlement_account", "4070281090000001234x"),
    ],
)
def test_malformed_requisites_rejected(field: str, value: str) -> None:
    with pytest.raises(DomainValidationError):
        make_organizer(**{field: value})


def test_incomplete_requisites_not_ready_for_payout() -> None:
    """Без счёта или БИК выплату не собрать, но сущность валидна."""
    organizer = make_organizer(legal_name="ООО «МойБренд»", bank_name="ПАО Сбербанк")
    assert organizer.has_payout_requisites is False
