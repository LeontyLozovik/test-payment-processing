from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    API_KEY: str

    DB_HOST: str = Field(default="payments-db")
    DB_PORT: int = Field(default=5432)
    POSTGRES_USER: str = Field(default="postgres")
    POSTGRES_PASSWORD: str = Field(default="postgres")
    POSTGRES_DB: str = Field(default="payments")

    RABBIT_HOST: str = Field(default="rabbit-mq")
    RABBIT_PORT: int = Field(default=5672)
    RABBITMQ_DEFAULT_USER: str = Field(default="guest")
    RABBITMQ_DEFAULT_PASS: str = Field(default="guest")
    RABBIT_VHOST: str = Field(default="/")

    DB_URL: str = Field(default="")
    DB_URL_SYNC: str = Field(default="")
    RABBIT_URL: str = Field(default="")

    API_KEY_NAME: str = Field(default="X-API-Key")

    PAYMENTS_NEW_TOPIC: str = Field(default="payments.new")
    PAYMENTS_EXCHANGE_NAME: str = Field(default="payments")
    PAYMENTS_DLX_NAME: str = Field(default="payments.dlx")
    PAYMENT_NEW_ROUTE: str = Field(default="payments.new")
    PAYMENT_RETRY_ROUTE: str = Field(default="payments.new.retry")
    PAYMENT_DLQ_ROUTE: str = Field(default="payments.new.dlq")
    PAYMENT_RETRY_DELAY_MS: int = Field(default=10000)

    MAX_CONSUMER_RETRIES: int = Field(default=3)

    OUTBOX_BASE_RETRY_DELAY_SECONDS: int = Field(default=3)
    OUTBOX_MAX_ATTEMPTS: int = Field(default=3)

    WEBHOOK_MAX_ATTEMPTS: int = Field(default=3)
    WEBHOOK_BASE_DELAY_SECONDS: int = Field(default=2)
    WEBHOOK_TIMEOUT_SECONDS: int = Field(default=10)

    DEBUG: bool = Field(default=False)

    model_config = SettingsConfigDict(env_file=".env.example", extra="ignore")

    def model_post_init(self, __context):
        if not self.DB_URL:
            self.DB_URL = (
                f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
                f"@{self.DB_HOST}:{self.DB_PORT}/{self.POSTGRES_DB}"
            )
        if not self.DB_URL_SYNC:
            self.DB_URL_SYNC = (
                f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.DB_HOST}"
                f":{self.DB_PORT}/{self.POSTGRES_DB}"
            )
        if not self.RABBIT_URL:
            vhost = (
                self.RABBIT_VHOST
                if self.RABBIT_VHOST.startswith("/")
                else f"/{self.RABBIT_VHOST}"
            )
            self.RABBIT_URL = (
                f"amqp://{self.RABBITMQ_DEFAULT_USER}:{self.RABBITMQ_DEFAULT_PASS}@{self.RABBIT_HOST}"
                f":{self.RABBIT_PORT}{vhost}"
            )


settings = AppSettings()  # type: ignore[reportCallIssue]
