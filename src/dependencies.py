from src.service.abstract_sender import NotificationSender
from src.service.webhooks import PaymentWebhookSender


def get_webhook_sender() -> NotificationSender:
    return PaymentWebhookSender()


def init_webhook_sender(
    sender: NotificationSender | None = None,
) -> NotificationSender:
    return sender if sender is not None else get_webhook_sender()
