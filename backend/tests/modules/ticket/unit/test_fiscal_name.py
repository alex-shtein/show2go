"""Наименование услуги для фискального чека: формат и обрезка до 128 символов."""

from datetime import UTC, datetime

from show2go.modules.ticket.application.fiscal import MAX_ITEM_NAME_LEN, build_receipt_item_name

STARTS_AT = datetime(2026, 7, 24, 16, 0, tzinfo=UTC)  # 19:00 МСК


def _name(**overrides) -> str:
    kwargs = {
        "event_title": "Концерт Глюк'oZa",
        "starts_at": STARTS_AT,
        "city": "Москва",
        "venue_address": "Крокус Сити Холл",
        "tier_name": "Стандарт",
    }
    kwargs.update(overrides)
    return build_receipt_item_name(**kwargs)


def test_format_and_moscow_time() -> None:
    assert _name() == "Концерт Глюк'oZa | 24.07.2026 19:00 | Москва, Крокус Сити Холл | Стандарт"


def test_venue_cut_first_title_intact() -> None:
    name = _name(
        venue_address="Крокус Сити Холл, Международная улица 20, 3 этаж, зал 4, вход с торца у главной парковки"
    )
    assert len(name) <= MAX_ITEM_NAME_LEN
    assert name.startswith("Концерт Глюк'oZa | 24.07.2026 19:00 | Москва, Крокус")
    assert "…" in name
    assert name.endswith("| Стандарт")


def test_title_cut_when_venue_cut_not_enough() -> None:
    name = _name(event_title="Большой фестиваль электронной музыки под открытым небом Sunrise", tier_name="VIP-ложа")
    assert len(name) <= MAX_ITEM_NAME_LEN
    assert "24.07.2026 19:00" in name
    assert name.endswith("| VIP-ложа")


def test_hard_limit_on_extremes() -> None:
    name = _name(
        event_title="Ф" * 200,
        city="Г" * 60,
        venue_address="А" * 200,
        tier_name="Т" * 40,
    )
    assert len(name) <= MAX_ITEM_NAME_LEN


def test_empty_venue_leaves_city_only() -> None:
    assert _name(venue_address="") == "Концерт Глюк'oZa | 24.07.2026 19:00 | Москва | Стандарт"
