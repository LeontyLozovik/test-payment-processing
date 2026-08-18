import asyncio
import logging

from src.db.session import async_session_maker
from src.rabbit.rabbit_declaration import broker, create_rabbit
from src.service.outbox import OutboxService

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s"
)

DISPATCH_BATCH_SIZE = 100
DISPATCH_POLL_INTERVAL_SECONDS = 1.0
DISPATCH_ERROR_BACKOFF_SECONDS = 3.0


async def run_outbox_dispatcher() -> None:
    async with broker:
        await create_rabbit()
        logger.info("Outbox dispatcher started")
        while True:
            try:
                async with async_session_maker() as session:
                    stats = await OutboxService(session).dispatch_pending_outbox(
                        limit=DISPATCH_BATCH_SIZE,
                    )
                    if stats.selected > 0:
                        logger.info("Outbox dispatch stats: %s", stats)
                await asyncio.sleep(DISPATCH_POLL_INTERVAL_SECONDS)
            except Exception:  # noqa: BLE001
                logger.exception("Outbox dispatcher iteration failed")
                await asyncio.sleep(DISPATCH_ERROR_BACKOFF_SECONDS)


if __name__ == "__main__":
    asyncio.run(run_outbox_dispatcher())
