"""Наименование услуги для фискального чека (тег 1030).

Формат: «Событие | дд.мм.гггг чч:мм | Город, адрес | Тариф», время московское.
Лимит 128 символов; при превышении режем сначала адрес площадки, затем название
события — дата, время, город и тариф не сокращаются никогда.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

MAX_ITEM_NAME_LEN = 128

_MOSCOW = ZoneInfo("Europe/Moscow")
_MIN_VENUE_LEN = 12  # короче адрес бессмысленен — лучше дальше резать название
_MIN_TITLE_LEN = 20


def _cut(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def build_receipt_item_name(
    *,
    event_title: str,
    starts_at: datetime,
    city: str,
    venue_address: str,
    tier_name: str,
) -> str:
    when = starts_at.astimezone(_MOSCOW).strftime("%d.%m.%Y %H:%M")

    def compose(title: str, venue: str) -> str:
        place = f"{city}, {venue}" if venue else city
        return f"{title} | {when} | {place} | {tier_name}"

    name = compose(event_title, venue_address)
    if len(name) <= MAX_ITEM_NAME_LEN:
        return name

    # 1. режем адрес площадки, но не короче _MIN_VENUE_LEN
    venue = _cut(venue_address, max(len(venue_address) - (len(name) - MAX_ITEM_NAME_LEN), _MIN_VENUE_LEN))
    name = compose(event_title, venue)
    if len(name) <= MAX_ITEM_NAME_LEN:
        return name

    # 2. режем название события
    title = _cut(event_title, max(len(event_title) - (len(name) - MAX_ITEM_NAME_LEN), _MIN_TITLE_LEN))
    return compose(title, venue)[:MAX_ITEM_NAME_LEN]
