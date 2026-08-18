from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from src.common.enums import Currency, PaymentStatus, ProcessingState
from src.models.payments import Payment


@dataclass(slots=True)
class PaymentDTO:
    payment_id: UUID
    status: PaymentStatus
    created_at: datetime
    amount: Decimal | None = None
    currency: Currency | None = None
    description: str | None = None
    metadata_: dict[str, Any] | None = None
    webhook_url: str | None = None
    processed_at: datetime | None = None

    @classmethod
    def from_model(cls, payment: Payment) -> PaymentDTO:
        return cls(
            payment_id=payment.payment_id,
            amount=payment.amount,
            currency=payment.currency,
            description=payment.description,
            metadata_=payment.metadata_,
            status=payment.status,
            webhook_url=payment.webhook_url,
            created_at=payment.created_at,
            processed_at=payment.processed_at,
        )


@dataclass(slots=True)
class PaymentProcessingResult:
    payment_id: UUID
    state: ProcessingState
    webhook_url: str | None = None
    webhook_payload: dict[str, Any] | None = None


@dataclass(slots=True)
class OutboxDispatchResult:
    selected: int
    sent: int
    failed: int
