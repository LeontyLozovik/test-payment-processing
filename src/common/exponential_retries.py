import random
from datetime import UTC, datetime, timedelta

from src.settings.base_settings import settings

BASE_RETRY_DELAY_SECONDS = settings.OUTBOX_BASE_RETRY_DELAY_SECONDS
MAX_OUTBOX_ATTEMPTS = settings.OUTBOX_MAX_ATTEMPTS


def backoff_delay(attempts: int) -> datetime:
    current_time = datetime.now(UTC)
    exponential_delay = BASE_RETRY_DELAY_SECONDS * (2 ** max(attempts - 1, 0))
    delay_with_jitter = random.uniform(0, exponential_delay)
    return current_time + timedelta(seconds=delay_with_jitter)


def attempts_exhausted(attempts: int) -> bool:
    return attempts >= MAX_OUTBOX_ATTEMPTS
