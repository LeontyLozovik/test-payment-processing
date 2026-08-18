import asyncio
import logging
from uuid import UUID

from faststream import AckPolicy, FastStream
from faststream.rabbit.annotations import RabbitMessage
from src.common.enums import DeliveryStatus, ProcessingState
from src.common.helpers import parse_retry_count, publish_to_dlq
from src.db.session import async_session_maker
from src.dependencies import get_webhook_sender
from src.rabbit.rabbit_declaration import (
    NEW_ROUTE,
    broker,
    create_rabbit,
    payments_exchange,
    payments_new_queue,
)
from src.service.abstract_sender import NotificationSender
from src.service.payment_processing import PaymentProcessingService
from src.settings.base_settings import settings

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s"
)

app = FastStream(broker)
webhook_sender: NotificationSender = get_webhook_sender()


@broker.subscriber(payments_new_queue, payments_exchange, ack_policy=AckPolicy.MANUAL)
async def handle_payment_created(message: dict, msg: RabbitMessage) -> None:
    payment_id_raw = message.get("payment_id")
    if not payment_id_raw:
        logger.warning("Skip message without payment_id: %s", message)
        try:
            await publish_to_dlq("missing_payment_id", message)
            await msg.ack()
        except Exception:
            await msg.nack(requeue=False)
        return

    try:
        payment_id = UUID(payment_id_raw)
    except ValueError:
        logger.warning("Skip message with invalid payment_id: %s", message)
        try:
            await publish_to_dlq(
                "invalid_payment_id", message, message_id=payment_id_raw
            )
            await msg.ack()
        except Exception:
            await msg.nack(requeue=False)
        return

    retries = parse_retry_count(msg, NEW_ROUTE)
    if retries >= settings.MAX_CONSUMER_RETRIES:
        logger.error("Retries exhausted for payment %s", payment_id)
        try:
            await publish_to_dlq(
                "consumer_retries_exhausted",
                {"payment_id": str(payment_id), "payload": message},
                message_id=str(payment_id),
            )
            await msg.ack()
            return
        except Exception:
            await msg.nack(requeue=False)
            return

    try:
        async with async_session_maker() as session:
            result = await PaymentProcessingService(session).process_payment_created(
                payment_id=payment_id
            )
            if result.state == ProcessingState.NOT_FOUND:
                logger.warning("Payment not found for message: %s", payment_id)
                await msg.ack()
                return
            if result.state == ProcessingState.ALREADY_PROCESSED:
                logger.info("Payment already processed: %s", payment_id)

            delivery_status = await webhook_sender.send(
                payment_id=result.payment_id,
                target_url=result.webhook_url,
                payload=result.webhook_payload or {},
            )
            if delivery_status == DeliveryStatus.DLQ_PUBLISH_FAILED:
                await msg.nack(requeue=False)
                return

            await msg.ack()
    except Exception:
        logger.exception("Temporary processing error for payment %s", payment_id)
        await msg.nack(requeue=False)


@app.after_startup
async def startup_declarations() -> None:
    await create_rabbit()


if __name__ == "__main__":
    asyncio.run(app.run())
