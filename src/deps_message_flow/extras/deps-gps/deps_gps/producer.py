from deps_gps.client import GCPPubSubClient

from deps_message_flow.messaging.common import IMessage
from deps_message_flow.messaging.producer import IMessageProducer


class GCPPubSubProducer(IMessageProducer):
    def __init__(self, client: GCPPubSubClient):
        self._client = client

    def send(self, destination: str, message: IMessage) -> None:
        self._client.publish(destination, message)
