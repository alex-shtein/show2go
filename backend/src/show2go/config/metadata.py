"""Сводный реестр metadata и схем Postgres для Alembic.

Импортирует модели всех модулей (чтобы таблицы зарегистрировались на своих
metadata) и собирает их в ALL_METADATA для autogenerate. Пополняется при
добавлении модуля. Схемы вшиты в сами модели.
"""

# auth
from show2go.modules.auth.infrastructure.db.models.credential import Base as AuthBase

# account
from show2go.modules.account.infrastructure.db.models.base import Base as AccountBase
import show2go.modules.account.infrastructure.db.models.profile  # noqa: F401
import show2go.modules.account.infrastructure.db.models.organizer  # noqa: F401
import show2go.modules.account.infrastructure.db.models.applied_transaction  # noqa: F401

# event (imperative registry)
from show2go.modules.event.infrastructure.db.models import mapper_registry as event_registry
import show2go.modules.event.infrastructure.db.models.event  # noqa: F401
import show2go.modules.event.infrastructure.db.models.ticket_tier  # noqa: F401
import show2go.modules.event.infrastructure.db.models.favorite  # noqa: F401
import show2go.modules.event.infrastructure.db.models.platform_settings  # noqa: F401

# finance
from show2go.modules.finance.infrastructure.db.models.base import Base as FinanceBase
import show2go.modules.finance.infrastructure.db.models.transaction  # noqa: F401
import show2go.modules.finance.infrastructure.db.models.payment_order  # noqa: F401

# ticket
from show2go.modules.ticket.infrastructure.db.models.ticket import Base as TicketBase
import show2go.modules.ticket.infrastructure.db.models.scanner_link  # noqa: F401
import show2go.modules.ticket.infrastructure.db.models.refund_request  # noqa: F401
import show2go.modules.ticket.infrastructure.db.models.payout_mark  # noqa: F401

# admin
from show2go.modules.admin.infrastructure.db.models.organizer_request import Base as AdminBase


# Схемы, которые нужно создать перед миграциями.
SCHEMAS: list[str] = ["auth", "accounts", "events", "finance", "tickets", "admin"]

# Список metadata для Alembic target_metadata.
ALL_METADATA = [
    AuthBase.metadata,
    AccountBase.metadata,
    event_registry.metadata,
    FinanceBase.metadata,
    TicketBase.metadata,
    AdminBase.metadata,
]
