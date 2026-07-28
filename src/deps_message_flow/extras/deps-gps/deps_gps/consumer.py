from typing import Any, Optional, Set

from deps_gps.client import GCPPubSubClient

from deps_message_flow.messaging.consumer import IMessageConsumer


class GCPPubSubConsumer(IMessageConsumer):
    def __init__(self, client: GCPPubSubClient):
        self._client = client

    def subscribe(self, channels: Set[str], handler: Any, *, queue: Optional[str] = None) -> None:
        self._client.subscribe(channels, handler)

    def start_consuming(self) -> None:
        self._client.start_receiving()
