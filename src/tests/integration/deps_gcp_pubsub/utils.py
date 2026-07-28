import json
import os
from functools import partial
from multiprocessing import Manager
from typing import Any, Callable, Dict, List

import pytest
from deps_gcp_pubsub.client import GooglePubSubClient
from deps_gcp_pubsub.subscription import Subscription
from google.api_core.exceptions import AlreadyExists
from google.cloud.pubsub_v1.subscriber.message import Message as GCPMessage

from deps_message_flow.messaging.common import Message

GCP_SERVICE_ACCOUNT_INFO = os.environ.get("GCP_SERVICE_ACCOUNT_INFO")
GCP_PROJECT_NAME = os.environ.get("GCP_PROJECT_NAME")
GCP_SUBSCRIPTION_NAME = "test-subscription"
GCP_TOPIC_PREFIX = "test-env-"
GCP_DEAD_LETTER_TOPIC_PREFIX = "dead-letter-"

GCP_TOPIC_NAME = "topic-1"
PAYLOAD = b"test message data"

HEADERS = {"header": "content", "event-aggregate-type": GCP_TOPIC_NAME}
HEADERS_WITH_CONTEXT = {"user": json.dumps({"name": "user"}), **HEADERS}
USER_CONTEXT_DATA = {"user": {"name": "user"}}

GCP_RESOURCES = {
    "topics": [
        GCP_TOPIC_PREFIX + GCP_TOPIC_NAME,
        GCP_DEAD_LETTER_TOPIC_PREFIX + GCP_TOPIC_PREFIX + GCP_TOPIC_NAME,
    ],
}


def skipper(test):
    return pytest.mark.skipif(
        GCP_PROJECT_NAME is None or GCP_SERVICE_ACCOUNT_INFO is None,
        reason="Not set in env variables a GCP_SERVICE_ACCOUNT_INFO or GCP_PROJECT_NAME",
    )(test)


def cleanup(gcp_pubsub_client: GooglePubSubClient) -> None:
    for subscription in gcp_pubsub_client.subscriptions:
        delete_subscription(gcp_pubsub_client, subscription=subscription.name)

    for topic in GCP_RESOURCES["topics"]:
        delete_topic(gcp_pubsub_client, topic=topic)


def subscribe(gcp_pubsub_client: GooglePubSubClient, channels: List[str], handler: Callable) -> None:
    for channel in channels:
        topic = GCP_TOPIC_PREFIX + channel

        topic_name = gcp_pubsub_client.producer.topic_path(GCP_PROJECT_NAME, topic)
        create_topic(gcp_pubsub_client, topic=topic_name)

        message_handler = partial(_callback_handler, handler)

        topic_subscription = gcp_pubsub_client.base_consumer.subscription_path(
            project=GCP_PROJECT_NAME,
            subscription=GCP_SUBSCRIPTION_NAME + "-" + topic,
        )
        subscription_request: Dict[str, Any] = {
            "name": topic_subscription,
            "topic": topic_name,
        }
        create_subscription(gcp_pubsub_client, subscription_request=subscription_request)
        gcp_pubsub_client.subscriptions.append(
            Subscription(name=topic_subscription, aggregate=topic, handler=_callback_handler),
        )

        streaming_pull_subscriber_future = gcp_pubsub_client.base_consumer.subscribe(
            subscription=topic_subscription,
            callback=message_handler,
        )

        streaming_pull_subscriber_future.add_done_callback(error_message_handler)


def error_message_handler(message) -> None:
    raise Exception("Message pull stopped error: %s", message)


def _callback_handler(handler: Callable, gcp_message: GCPMessage) -> None:
    if gcp_message:
        message = Message(payload=gcp_message.data, headers=dict(gcp_message.attributes))
        handler(message)
        gcp_message.ack()
    else:
        gcp_message.nack()


def publish(gcp_pubsub_client: GooglePubSubClient, topic_name: str, payload: bytes, headers: Dict[str, Any]) -> str:
    publish_future = gcp_pubsub_client.producer.publish(
        topic=gcp_pubsub_client.producer.topic_path(GCP_PROJECT_NAME, topic_name),
        data=payload,
        **headers,
    )

    message_id = publish_future.result()
    return message_id


def create_topic(gcp_pubsub_client: GooglePubSubClient, topic: str) -> None:
    try:
        gcp_pubsub_client.producer.create_topic(name=topic)
    except AlreadyExists:
        pass


def create_subscription(gcp_pubsub_client: GooglePubSubClient, subscription_request: Dict[str, Any]) -> None:
    try:
        gcp_pubsub_client.base_consumer.create_subscription(request=subscription_request)
    except AlreadyExists:
        pass


def delete_topic(gcp_pubsub_client: GooglePubSubClient, topic: str) -> None:
    try:
        topic_name = gcp_pubsub_client.producer.topic_path(GCP_PROJECT_NAME, topic)
        gcp_pubsub_client.producer.delete_topic(topic=topic_name)
    except Exception:
        pass


def delete_subscription(gcp_pubsub_client: GooglePubSubClient, subscription: str) -> None:
    try:
        gcp_pubsub_client.base_consumer.delete_subscription(subscription=subscription)
    except Exception:
        pass


class UserContext:
    def __init__(self):
        self._value = Manager().Value(dict, {})

    def get(self, default=None):
        return self._value.get() or default

    def set(self, value):
        self._value.set(value)

    def clear(self):
        self._value.set({})
