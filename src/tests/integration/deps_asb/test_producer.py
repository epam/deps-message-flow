import json
from threading import Thread

import pytest

from tests.integration.deps_asb.utils import (
    CHANNEL,
    SUB_NAME,
    TOPIC_NAME,
    USER_CONTEXT_DATA,
    publish_message_handler,
    read_data_from_subscription,
    skipper,
)


@pytest.mark.asb
@skipper
def test_asb_producer(asb_producer, message):
    asb_producer.send(CHANNEL, message)
    messages = read_data_from_subscription(topic_name=TOPIC_NAME, sub_name=SUB_NAME)

    assert json.loads(str(messages[0])) == {
        "payload": message.payload.decode(),
        "headers": message.headers,
    }


@pytest.mark.asb
@skipper
def test_asb_producer_with_user_context(asb_producer, message, user_context):
    asb_producer._client.user_context = user_context
    user_context.set(USER_CONTEXT_DATA)
    asb_producer.send(CHANNEL, message)
    messages = read_data_from_subscription(topic_name=TOPIC_NAME, sub_name=SUB_NAME)

    assert USER_CONTEXT_DATA in json.loads(str(messages[0]))["headers"].values()


@pytest.mark.asb
@skipper
def test_asb_producer_client_closing(asb_producer, message):
    worker1 = Thread(target=publish_message_handler, args=(asb_producer, CHANNEL, message))
    worker2 = Thread(target=publish_message_handler, args=(asb_producer, CHANNEL, message))
    worker1.start()
    worker2.start()
    worker1.join()
    worker2.join()

    messages = read_data_from_subscription(topic_name=TOPIC_NAME, sub_name=SUB_NAME, message_count=2)

    del worker1
    del worker2

    assert not asb_producer._client._sender_manager.data
    assert len(messages) == 2
