"""SQLAlchemy модель отметки «выплачено» по событию (этап В).

Информационный флаг-памятка: менеджер вручную перевёл деньги организатору и
отмечает событие как выплаченное, чтобы не путаться. Денежной логики нет.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from show2go.modules.ticket.infrastructure.db.models.ticket import Base


class PayoutMarkModel(Base):
    __tablename__ = "payout_marks"
    __table_args__ = ({"schema": "tickets"},)

    event_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    paid_by: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
