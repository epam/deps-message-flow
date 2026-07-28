from typing import TYPE_CHECKING

from deps_message_flow.messaging.common import IMessage
from deps_message_flow.messaging.producer import IMessageProducer

from .client import RabbitMQClient

if TYPE_CHECKING:
    from .new_producer import RabbitMQProducer as NewRabbitMQProducer

__all__ = ["RabbitMQProducer"]


class RabbitMQProducer(IMessageProducer):
    """Dummy class to satisfy existing interface in client services"""

    def __init__(self, client: RabbitMQClient) -> None:
        self._client = client

    def send(self, destination: str, message: IMessage) -> None:
        producer: "NewRabbitMQProducer" = self._client.get_producer()
        producer.send(channel=destination, message=message)
