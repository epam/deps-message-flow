import json

from deps_kafka.client import KafkaClient

from deps_message_flow.messaging.common import IMessage
from deps_message_flow.messaging.producer import IMessageProducer


class KafkaProducer(IMessageProducer):
    def __init__(self, client: KafkaClient) -> None:
        self._client = client

    def send(self, destination: str, message: IMessage) -> None:
        data = json.loads(message.payload)
        key = data.get("document_id", None) or message.get_id()
        self._client.publish(
            topic=destination,
            key=str(key),
            payload=message.payload,
            headers=message.headers,
        )
