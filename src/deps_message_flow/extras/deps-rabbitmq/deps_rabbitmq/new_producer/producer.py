import logging
from contextvars import ContextVar
from typing import Any, Optional
from uuid import uuid4

import pika
from pika.adapters.blocking_connection import BlockingChannel

from deps_message_flow.messaging.common import IMessage

from ..retry_manager import RetryConfig
from ._producer_construction import ProducerMeta
from .exchange_not_found_handler import exchange_not_found_handler

__all__ = ["RabbitMQProducer"]


class RabbitMQProducer(metaclass=ProducerMeta):
    ID: str = "RabbitMQMessageID"

    def __init__(
        self,
        dsn: str,
        user_context: ContextVar[dict[str, str]],
        id: str = "MessageFlowRabbitMQ",
        *,
        retry_config: RetryConfig = RetryConfig(),
    ) -> None:
        self._logger = logging.getLogger(__name__)

        self._dsn = dsn
        self._user_context = user_context
        self._id = id

        self._retry_config = retry_config

        self._connection: Optional[pika.BlockingConnection] = None
        self._channel: Optional[BlockingChannel] = None

    def get_connection(self) -> pika.BlockingConnection:
        return pika.BlockingConnection(pika.URLParameters(self._dsn))

    def get_channel(self) -> BlockingChannel:
        channel = self.get_connection().channel()
        channel.confirm_delivery()

        return channel

    @exchange_not_found_handler
    def send(self, channel: str, message: IMessage) -> None:
        self.get_channel().basic_publish(
            exchange=channel,
            routing_key="#",
            body=message.payload,
            properties=pika.BasicProperties(headers=self._make_message_headers(message.headers)),
        )

    def close(self) -> None:
        self.get_channel().close()
        self.get_connection().close()

    def set_user_context(self, user_context: ContextVar[dict[str, str]]):
        self._user_context = user_context

    def _make_message_headers(self, raw_headers: Optional[dict[str, Any]]) -> dict[str, Any]:
        headers = raw_headers or {}
        headers.update({"RabbitMQMessageID": uuid4().hex})
        headers.update({"x-user-creds": self._user_context.get({})})

        return headers
