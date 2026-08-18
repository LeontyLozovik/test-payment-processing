import logging

from sqlalchemy.ext.asyncio import AsyncSession
from src.common.dto import OutboxDispatchResult
from src.common.exponential_retries import (
    attempts_exhausted,
    backoff_delay,
)
from src.db.uow.unit_of_work import UnitOfWork
from src.rabbit.rabbit_producer import publish_payment_new, publish_payment_to_dlq

logger = logging.getLogger(__name__)


class OutboxService:
    def __init__(self, session: AsyncSession) -> None:
        self.uow = UnitOfWork(session)

    async def dispatch_pending_outbox(self, limit: int = 100) -> OutboxDispatchResult:
        sent_count = 0
        failed_count = 0

        messages = await self.uow.outbox.get_ready_for_dispatch(limit=limit)

        for message in messages:
            try:
                await publish_payment_new(message.payload, message_id=str(message.id))
                self.uow.outbox.mark_published(message)
                sent_count += 1
                await self.uow.commit()
            except Exception:  # noqa: BLE001
                logger.exception("Outbox message publish failed: %s", message.id)
                attempts = message.retry_count + 1

                if attempts_exhausted(attempts=attempts):
                    self.uow.outbox.mark_failed(message, attempts=attempts)
                    failed_count += 1
                    await publish_payment_to_dlq(
                        message.payload,
                        message_id=str(message.id),
                    )
                else:
                    self.uow.outbox.schedule_retry(
                        message,
                        attempts=attempts,
                        next_retry_at=backoff_delay(attempts=attempts),
                    )
                await self.uow.commit()

        return OutboxDispatchResult(
            selected=len(messages),
            sent=sent_count,
            failed=failed_count,
        )
