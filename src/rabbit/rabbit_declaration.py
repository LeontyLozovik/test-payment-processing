from faststream.rabbit import RabbitBroker, RabbitExchange, RabbitQueue
from src.settings.base_settings import settings

PAYMENTS_EXCH = settings.PAYMENTS_EXCHANGE_NAME
PAYMENTS_DLX = settings.PAYMENTS_DLX_NAME

NEW_ROUTE = settings.PAYMENT_NEW_ROUTE
RETRY_ROUTE = settings.PAYMENT_RETRY_ROUTE
DLQ_ROUTE = settings.PAYMENT_DLQ_ROUTE

PAYMENTS_RETRY_DELAY_MS = settings.PAYMENT_RETRY_DELAY_MS

payments_exchange = RabbitExchange(PAYMENTS_EXCH, durable=True)
payments_dlx_exchange = RabbitExchange(PAYMENTS_DLX, durable=True)

payments_new_queue = RabbitQueue(
    name=NEW_ROUTE,
    durable=True,
    routing_key=NEW_ROUTE,
    arguments={
        "x-dead-letter-exchange": PAYMENTS_DLX,
        "x-dead-letter-routing-key": RETRY_ROUTE,
    },
)

payments_retry_queue = RabbitQueue(
    name=RETRY_ROUTE,
    durable=True,
    routing_key=RETRY_ROUTE,
    arguments={
        "x-message-ttl": PAYMENTS_RETRY_DELAY_MS,
        "x-dead-letter-exchange": PAYMENTS_EXCH,
        "x-dead-letter-routing-key": NEW_ROUTE,
    },
)

payments_new_dlq_queue = RabbitQueue(
    name=DLQ_ROUTE,
    durable=True,
    routing_key=DLQ_ROUTE,
)

broker = RabbitBroker(settings.RABBIT_URL)


async def create_rabbit() -> None:
    await broker.declare_exchange(payments_exchange)
    await broker.declare_exchange(payments_dlx_exchange)

    await broker.declare_queue(payments_new_queue)
    await broker.declare_queue(payments_retry_queue)
    await broker.declare_queue(payments_new_dlq_queue)
