from datetime import UTC, datetime

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from src.common.enums import OutboxStatus
from src.models.outbox import Outbox


class OutboxRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def add(self, outbox: Outbox) -> None:
        self._session.add(outbox)

    async def get_ready_for_dispatch(self, limit: int) -> list[Outbox]:
        query = (
            select(Outbox)
            .where(Outbox.status == OutboxStatus.PENDING)
            .where(
                or_(
                    Outbox.backoff_delay.is_(None),
                    Outbox.backoff_delay <= datetime.now(UTC),
                )
            )
            .order_by(Outbox.created_at.asc())
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        result = await self._session.scalars(query)
        return list(result)

    def mark_published(self, message: Outbox) -> None:
        message.status = OutboxStatus.PUBLISHED
        message.published_at = datetime.now(UTC)
        message.backoff_delay = None

    def schedule_retry(
        self,
        message: Outbox,
        attempts: int,
        next_retry_at: datetime,
    ) -> None:
        message.retry_count = attempts
        message.backoff_delay = next_retry_at

    def mark_failed(
        self,
        message: Outbox,
        attempts: int,
        error: str | None = None,
    ) -> None:
        message.status = OutboxStatus.FAILED
        message.retry_count = attempts
        message.backoff_delay = None
