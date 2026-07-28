import queue
from functools import partial
from queue import Queue
from threading import Thread
from time import sleep

import pytest
from deps_gcp_pubsub import GooglePubSubClient
from deps_gcp_pubsub.consumer import GooglePubSubConsumer
from deps_gcp_pubsub.settings import GooglePubSubSettings

from deps_message_flow.messaging.common import Message

from .utils import (
    GCP_TOPIC_NAME,
    GCP_TOPIC_PREFIX,
    HEADERS,
    HEADERS_WITH_CONTEXT,
    PAYLOAD,
    USER_CONTEXT_DATA,
    UserContext,
    cleanup,
    publish,
    skipper,
)


def message_handler(handler_message_queue, message: Message):
    handler_message_queue.put(message)


@pytest.mark.gcp_pubsub
@skipper
def test_gcp_pubsub_consumer(
    gcp_pubsub_settings: GooglePubSubSettings,
    message_queue: Queue,
):
    client = GooglePubSubClient("*", settings=gcp_pubsub_settings)
    gcp_pubsub_consumer = GooglePubSubConsumer(client=client)
    gcp_pubsub_consumer.subscribe(
        channels={GCP_TOPIC_NAME},
        handler=partial(message_handler, message_queue),
    )

    worker = Thread(target=gcp_pubsub_consumer.start_consuming)
    worker.start()
    sleep(5)

    publish(client, GCP_TOPIC_PREFIX + GCP_TOPIC_NAME, PAYLOAD, HEADERS)

    try:
        message_received = message_queue.get(timeout=10)
        assert message_received.payload == PAYLOAD
        assert message_received.headers == HEADERS
    except queue.Empty:
        assert False, "Message not received"
    finally:
        worker.join(10)
        cleanup(client)


@pytest.mark.gcp_pubsub
@skipper
def test_gcp_pubsub_consumer_with_user_context(
    gcp_pubsub_settings: GooglePubSubSettings,
    message_queue: Queue,
):
    client = GooglePubSubClient("*", settings=gcp_pubsub_settings)
    gcp_pubsub_consumer_with_context = GooglePubSubConsumer(client=client)

    user_context = UserContext()
    user_context.set({"user": {"test": [1, 2, 3]}})
    client.user_context = user_context

    gcp_pubsub_consumer_with_context.subscribe(
        channels={GCP_TOPIC_NAME},
        handler=partial(message_handler, message_queue),
    )
    worker = Thread(target=gcp_pubsub_consumer_with_context.start_consuming)
    worker.start()
    sleep(5)

    publish(client, GCP_TOPIC_PREFIX + GCP_TOPIC_NAME, PAYLOAD, HEADERS_WITH_CONTEXT)
    try:
        message_received = message_queue.get(timeout=10)
        assert message_received.payload == PAYLOAD
        assert client.user_context.get() == USER_CONTEXT_DATA["user"]
    except queue.Empty:
        assert False, "Message not received"
    finally:
        worker.join(10)
        cleanup(client)
