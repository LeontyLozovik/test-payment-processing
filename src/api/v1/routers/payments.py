from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, status
from src.api.v1.schemas.schemas import (
    PaymentCreateResponseSchema,
    PaymentResponseSchema,
    PaymentSchema,
)
from src.db.session import DBSession
from src.service.payment_service import PaymentService

payments_router = APIRouter(
    prefix="/payments",
    tags=["payments"],
)


@payments_router.get(
    "/{payment_id}",
    response_model=PaymentResponseSchema,
    status_code=status.HTTP_200_OK,
)
async def get_payment(payment_id: UUID, session: DBSession):
    payment = await PaymentService(session).get_payment(payment_id=payment_id)
    if payment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found",
        )

    return payment


@payments_router.post(
    "/",
    response_model=PaymentCreateResponseSchema,
    status_code=status.HTTP_202_ACCEPTED,
)
async def post_payment(
    payment: PaymentSchema,
    session: DBSession,
    idempotency_key: str = Header(
        min_length=1, max_length=255, alias="Idempotency-Key"
    ),
):
    new_payment = await PaymentService(session).create_payment(
        data=payment,
        idempotency_key=idempotency_key,
    )
    return new_payment
