from typing import Any, Optional, Set

from deps_kafka.client import KafkaClient

from deps_message_flow.messaging.consumer import IMessageConsumer


class KafkaConsumer(IMessageConsumer):
    def __init__(self, client: KafkaClient) -> None:
        self._client = client

    def subscribe(self, channels: Set[str], handler: Any, *, queue: Optional[str] = None) -> None:
        for channel in channels:
            self._client.subscribe(channel, handler)

    def start_consuming(self) -> None:
        self._client.start_consuming()
