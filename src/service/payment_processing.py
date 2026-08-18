import asyncio
import random
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from src.common.dto import PaymentProcessingResult
from src.common.enums import PaymentStatus, ProcessingState
from src.db.uow.unit_of_work import UnitOfWork


class PaymentProcessingService:
    def __init__(self, session: AsyncSession) -> None:
        self.uow = UnitOfWork(session)

    async def process_payment_created(
        self, payment_id: UUID
    ) -> PaymentProcessingResult:
        payment = await self.uow.payments.get_by_id_for_update(payment_id)
        if payment is None:
            return PaymentProcessingResult(
                payment_id=payment_id,
                state=ProcessingState.NOT_FOUND,
            )

        if payment.processed_at is not None:
            return PaymentProcessingResult(
                state=ProcessingState.ALREADY_PROCESSED,
                payment_id=payment_id,
                webhook_url=payment.webhook_url,
                webhook_payload=_build_webhook_payload(
                    payment_id=payment.payment_id,
                    status=payment.status.value,
                    processed_at=payment.processed_at,
                ),
            )

        await asyncio.sleep(random.uniform(2, 5))
        payment.status = _calculate_payment_status(random.random())
        payment.processed_at = datetime.now(UTC)
        await self.uow.commit()

        webhook_payload = _build_webhook_payload(
            payment_id=payment.payment_id,
            status=payment.status.value,
            processed_at=payment.processed_at,
        )
        return PaymentProcessingResult(
            state=ProcessingState.PROCESSED,
            payment_id=payment.payment_id,
            webhook_url=payment.webhook_url,
            webhook_payload=webhook_payload,
        )


def _build_webhook_payload(
    payment_id: UUID, status: str, processed_at: datetime | None
) -> dict[str, Any]:
    return {
        "payment_id": str(payment_id),
        "status": status,
        "processed_at": processed_at.isoformat() if processed_at else None,
    }


def _calculate_payment_status(random_num: float) -> PaymentStatus:
    return PaymentStatus.SUCCEEDED if random_num < 0.9 else PaymentStatus.FAILED
