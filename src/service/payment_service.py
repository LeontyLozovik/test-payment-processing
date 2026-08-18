from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from src.api.v1.schemas.schemas import PaymentSchema
from src.common.dto import PaymentDTO
from src.common.enums import OutboxStatus, PaymentStatus
from src.db.uow.unit_of_work import UnitOfWork
from src.models.outbox import Outbox
from src.models.payments import Payment
from src.settings.base_settings import settings


class PaymentService:
    def __init__(self, session: AsyncSession) -> None:
        self.uow = UnitOfWork(session)

    async def get_payment(self, payment_id: UUID) -> PaymentDTO | None:
        payment = await self.uow.payments.get_by_id(payment_id)
        if payment is None:
            return None
        return PaymentDTO.from_model(payment)

    async def create_payment(
        self, data: PaymentSchema, idempotency_key: str
    ) -> PaymentDTO:
        existing = await self.uow.payments.get_by_idempotency_key(
            idempotency_key=idempotency_key
        )
        if existing:
            if not self._check_payment_payload(existing, data):
                raise ValueError(
                    "Idempotency key already exists with different parameters."
                )
            return PaymentDTO.from_model(existing)

        payment = Payment(
            amount=data.amount,
            currency=data.currency,
            description=data.description,
            metadata_=data.metadata,
            status=PaymentStatus.PENDING,
            idempotency_key=idempotency_key,
            webhook_url=str(data.webhook_url) if data.webhook_url else None,
        )
        self.uow.payments.add(payment)
        try:
            await self.uow.flush()
        except IntegrityError as error:
            await self.uow.rollback()
            existing = await self.uow.payments.get_by_idempotency_key(
                idempotency_key=idempotency_key
            )
            if existing is None:
                raise
            if not self._check_payment_payload(existing, data):
                raise ValueError(
                    "Idempotency key already exists with different parameters."
                ) from error
            return PaymentDTO.from_model(existing)

        outbox_message = Outbox(
            event_type=settings.PAYMENTS_NEW_TOPIC,
            payload={
                "payment_id": str(payment.payment_id),
                "idempotency_key": idempotency_key,
            },
            status=OutboxStatus.PENDING,
        )

        self.uow.outbox.add(outbox_message)
        await self.uow.commit()
        await self.uow.payments.refresh(payment)
        return PaymentDTO.from_model(payment)

    @staticmethod
    def _check_payment_payload(existing: Payment, data: PaymentSchema) -> bool:
        return (
            existing.amount == data.amount
            and existing.currency == data.currency
            and existing.description == data.description
            and existing.metadata_ == data.metadata
            and existing.webhook_url
            == (str(data.webhook_url) if data.webhook_url else None)
        )
