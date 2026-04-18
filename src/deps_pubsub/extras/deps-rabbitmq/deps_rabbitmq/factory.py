from contextvars import ContextVar
from typing import Any

from .new_consumer import RabbitMQConsumer
from .new_producer import RabbitMQProducer
from .settings import NewRabbitMQSettings

__all__ = ["RabbitMQFactory"]


class RabbitMQFactory:
    def __init__(self, user_context: ContextVar[dict[str, Any]], consumer_type: str) -> None:
        self._settings = NewRabbitMQSettings()
        self._user_context = user_context
        self._consumer_type = consumer_type

    def create_consumer(self) -> RabbitMQConsumer:
        return RabbitMQConsumer(
            self._settings.message_broker_connection_string,
            user_context=self._user_context,
            id=self._consumer_type,
        )

    def create_producer(self) -> RabbitMQProducer:
        return RabbitMQProducer(
            self._settings.message_broker_connection_string,
            user_context=self._user_context,
            id=self._consumer_type,
        )
