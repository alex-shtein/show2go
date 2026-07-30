"""Проверка саги покупки (вариант B) против реальной БД через DI-контейнер.

Посев данных → покупка → проверка атомарности (баланс/слот/билет/транзакция).
Затем нехватка средств → проверка полного отката.
"""

import asyncio
import os
import uuid
from datetime import UTC, datetime

import asyncpg

from show2go.config.container import build_container
from show2go.modules.ticket.application.dtos.ticket import PurchaseTicketDTO
from show2go.modules.ticket.application.use_cases.ticket import PurchaseTicketUseCase
from show2go.modules.account.application.exceptions import InsufficientFundsError

DSN = f"postgresql://{os.environ['POSTGRES_USER']}:{os.environ['POSTGRES_PASSWORD']}@{os.environ['POSTGRES_HOST']}:{os.environ['POSTGRES_PORT']}/{os.environ['POSTGRES_DB']}"


async def seed(conn, account_id, event_id, balance):
    await conn.execute("DELETE FROM tickets.tickets")
    await conn.execute("DELETE FROM finance.transactions")
    await conn.execute("DELETE FROM accounts.profiles")
    await conn.execute("DELETE FROM events.events")
    await conn.execute(
        """INSERT INTO accounts.profiles
        (account_id,email,username,first_name,last_name,gender,is_active,is_banned,showcash_balance,created_at)
        VALUES ($1,$2,$3,'Тест','Покупатель','m',true,false,$4,now())""",
        account_id, f"{account_id}@t.io", f"u{str(account_id)[:8]}", balance,
    )
    await conn.execute(
        """INSERT INTO events.events
        (id,organizer_id,title,description,venue_address,city,starts_at,status,moderation_status,moderation_type,ticket_price,tickets_total,tickets_left,created_at)
        VALUES ($1,$2,'Концерт','Описание','ул. 1','Москва',now(),'published','approved','create',100,10,10,now())""",
        event_id, uuid.uuid4(),
    )


async def purchase(account_id, event_id):
    container = build_container()
    try:
        async with container() as req:
            uc = await req.get(PurchaseTicketUseCase)
            return await uc.execute(
                PurchaseTicketDTO(event_id=event_id, account_id=account_id, tier_id=uuid.uuid4(), use_showcash=False)
            )
    finally:
        await container.close()


async def main():
    conn = await asyncpg.connect(DSN)
    account_id, event_id = uuid.uuid4(), uuid.uuid4()

    # ── 1. Happy path: баланс 1000, цена 100 ──
    await seed(conn, account_id, event_id, 1000)
    await purchase(account_id, event_id)

    tickets = await conn.fetchval("SELECT count(*) FROM tickets.tickets")
    balance = await conn.fetchval("SELECT showcash_balance FROM accounts.profiles WHERE account_id=$1", account_id)
    left = await conn.fetchval("SELECT tickets_left FROM events.events WHERE id=$1", event_id)
    txs = await conn.fetchval("SELECT count(*) FROM finance.transactions")
    print(f"[happy] билетов={tickets} баланс={balance} слотов_осталось={left} транзакций={txs}")
    assert tickets == 1, "билет не создан"
    assert balance == 100*9 or balance == 900, f"баланс не списан: {balance}"
    assert left == 9, "слот не уменьшен"
    assert txs == 1, "транзакция не записана"
    print("  ✓ атомарная покупка: билет+баланс+слот+транзакция согласованы")

    # ── 2. Нехватка средств: баланс 50 < цена 100 → полный откат ──
    await seed(conn, account_id, event_id, 50)
    raised = False
    try:
        await purchase(account_id, event_id)
    except InsufficientFundsError:
        raised = True

    tickets = await conn.fetchval("SELECT count(*) FROM tickets.tickets")
    balance = await conn.fetchval("SELECT showcash_balance FROM accounts.profiles WHERE account_id=$1", account_id)
    left = await conn.fetchval("SELECT tickets_left FROM events.events WHERE id=$1", event_id)
    txs = await conn.fetchval("SELECT count(*) FROM finance.transactions")
    print(f"[rollback] исключение={raised} билетов={tickets} баланс={balance} слотов={left} транзакций={txs}")
    assert raised, "InsufficientFundsError не брошено"
    assert tickets == 0 and txs == 0, "частичные данные остались — откат не сработал"
    assert balance == 50, f"баланс изменился: {balance}"
    assert left == 10, f"слот изменился при откате: {left}"
    print("  ✓ откат: ничего не записано, слот и баланс нетронуты")

    await conn.close()
    print("\nИТОГ: сага (вариант B) атомарна — happy path и rollback корректны.")


# Ручная интеграционная проверка (нужна живая БД):
#   PYTHONPATH=src python tests/integration/check_purchase_saga.py
if __name__ == "__main__":
    asyncio.run(main())
