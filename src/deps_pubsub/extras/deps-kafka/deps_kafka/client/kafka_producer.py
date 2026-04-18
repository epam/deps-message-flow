import json
import logging
from logging import Logger
from typing import Any, Dict, Optional

from confluent_kafka import KafkaException, Producer
from deps_kafka.constants import CompositeHeaders


class KafkaProducerClient:
    def __init__(self, config: Dict[str, Any], logger: Logger = logging.getLogger(__name__)):
        # TODO 4: Elchyn add serializers
        # TODO 5: Elchyn add batching of messages
        # TODO 6: Elchyn add message compression seems like snappy is optimal for text based messages like JSON
        self._config = config

        self._producer = Producer(**self._config)

        self._logger = logger

    def publish(
        self, topic: str, message: bytes, *, key: bytes = b"", headers: Optional[Dict[str, str]] = None
    ) -> None:
        self._producer.produce(
            topic,
            key=key,
            value=message,
            headers=self._prepare_headers(headers) if headers else headers,
            callback=self._delivery_callback,
        )
        self._producer.flush()

    def _delivery_callback(self, err, msg):
        if err:
            self._logger.error("Error on sending message: %s", err)
            raise KafkaException(err)
        self._logger.debug(
            "Sent message to topic: %s, partition: %s, offset: %s, timestamp: %s",
            msg.topic(),
            msg.partition(),
            msg.offset(),
            msg.timestamp(),
        )

    @staticmethod
    def _prepare_headers(headers: Dict[str, str]) -> Dict[str, bytes]:
        return {
            key: json.dumps(value).encode() if key == CompositeHeaders.ROUTING_INFO else value.encode()
            for key, value in headers.items()
        }
