import queue
from functools import partial
from queue import Queue
from threading import Thread
from time import sleep

import pytest
from deps_gcp_pubsub import GooglePubSubClient
from deps_gcp_pubsub.producer import GooglePubSubProducer
from deps_gcp_pubsub.settings import GooglePubSubSettings

from deps_message_flow.messaging.common import Message

from .utils import GCP_TOPIC_NAME, PAYLOAD, cleanup, skipper, subscribe


@pytest.mark.gcp_pubsub
@skipper
def test_gcp_pubsub_producer(
    gcp_pubsub_settings: GooglePubSubSettings,
    message_queue: Queue,
    message: Message,
):
    client = GooglePubSubClient("*", settings=gcp_pubsub_settings)
    producer = GooglePubSubProducer(client=client)

    subscribe_worker = Thread(
        target=subscribe,
        args=(client, [GCP_TOPIC_NAME], partial(callback_handler, message_queue)),
    )
    subscribe_worker.start()
    sleep(10)

    producer.send(GCP_TOPIC_NAME, message)

    try:
        message_received = message_queue.get(timeout=20)
        assert message_received.payload == PAYLOAD
        assert message_received.headers == message.headers
    except queue.Empty:
        assert False, "Message not received"
    finally:
        subscribe_worker.join(20)
        cleanup(client)


def callback_handler(handler_message_queue, received_gcp_message: Message):
    handler_message_queue.put(received_gcp_message)
