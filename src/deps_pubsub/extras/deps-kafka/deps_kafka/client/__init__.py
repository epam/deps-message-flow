#
# Copyright © 2021 EPAM Systems, Inc. All Rights Reserved. All information contained herein is, and remains the
# property of EPAM Systems, Inc. and/or its suppliers and is protected by international intellectual
# property law. Dissemination of this information or reproduction of this material is strictly forbidden,
# unless prior written permission is obtained from EPAM Systems, Inc
#

import json
import logging
from contextvars import ContextVar
from multiprocessing import current_process
from time import sleep
from typing import Any, Callable, Dict, Optional, Type

from confluent_kafka.admin import AdminClient, NewTopic
from deps_kafka.client.kafka_consumer import KafkaConsumerClient
from deps_kafka.client.kafka_producer import KafkaProducerClient
from deps_kafka.config import KafkaSettings

from deps_pubsub.events.common.event_message_headers import EventMessageHeaders
from deps_pubsub.messaging.common.message import Message

__all__ = [
    "KafkaClient",
]


# Seems like one kafka producer can't be used in different processes
# https://github.com/confluentinc/confluent-kafka-python/issues/351
class _ProducerClientManager:
    def __init__(self):
        self._producers: Dict[Optional[int], KafkaProducerClient] = {}

    def __get__(self, instance: "KafkaClient", owner: Type["KafkaClient"]) -> KafkaProducerClient:
        pid = current_process().pid
        if pid not in self._producers:
            self._pid = pid
            self._producers[pid] = KafkaProducerClient(
                config={
                    **instance.settings.get_producer_config(),
                    instance.broker_host_key: instance.broker_host,
                },
                logger=instance.logger,
            )

        return self._producers[pid]


class _ConsumerClientManager:
    def __init__(self):
        self._consumers: Dict[Optional[int], KafkaConsumerClient] = {}

    def __get__(self, instance: "KafkaClient", owner: Type["KafkaClient"]) -> KafkaConsumerClient:
        pid = current_process().pid
        if pid not in self._consumers:
            self._consumers[pid] = KafkaConsumerClient(
                config={
                    **instance.settings.get_consumer_config(),
                    instance.broker_host_key: instance.broker_host,
                },
                logger=instance.logger,
                dlx_producer=instance.producer_client,
            )
        return self._consumers[pid]


class KafkaClient:
    broker_host_key = "bootstrap.servers"
    producer_client = _ProducerClientManager()
    consumer_client = _ConsumerClientManager()

    def __init__(
        self, broker_host, *, settings: Optional[KafkaSettings] = None, logger: Optional[logging.Logger] = None
    ):
        self.broker_host = broker_host
        self.settings = settings or KafkaSettings()
        self.logger = logger or logging.getLogger(__name__)

        self._admin_client = AdminClient({**self.settings.get_admin_config(), self.broker_host_key: broker_host})

        self._subscriptions: Dict[str, Callable] = {}

        self.user_context: Optional[ContextVar[Dict[str, Any]]] = None

    def publish(self, topic: str, key: str, payload: bytes, headers: Dict[str, str]) -> None:
        if self.user_context is not None:
            user = self.user_context.get({})
            headers.update({"user": json.dumps(user)})
            if tenant := user.get("organisation"):
                headers.update({EventMessageHeaders.TENANT: tenant})
        self.producer_client.publish(
            topic=topic,
            key=key.encode(),
            message=payload,
            headers=headers,
        )

    def subscribe(self, topic: str, handler: Callable) -> None:
        self._subscriptions[topic] = handler
        self._admin_client.create_topics([NewTopic(topic, self.settings.default_topic_partition_count)])
        while topic not in self._admin_client.list_topics().topics:
            sleep(0.1)

    def start_consuming(self) -> None:
        if not self._subscriptions:
            raise ValueError("Subscriptions are not set")

        def handle_message(payloads: bytes, headers: Dict[str, Any], topic: str):
            if self.user_context:
                self.user_context.set(headers.pop("user", "{}"))

            handler = self._subscriptions[topic]
            return handler(Message(payload=payloads, headers=headers))

        self.consumer_client.subscribe(list(self._subscriptions), handle_message, dlx_topic=self.settings.dlx_topic)
        self.consumer_client.start_consuming()

    def close(self) -> None:
        self.consumer_client.close_connection()
