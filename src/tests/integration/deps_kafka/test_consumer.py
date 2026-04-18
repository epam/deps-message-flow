import json

import pytest

import tests.integration.deps_kafka.config as config
from tests.integration.deps_kafka.kafka_utils import (
    UserContext,
    read_from_topic,
    write_to_topic,
)


def decode_message(msg):
    return msg.payload.decode()


def increase_message(msg):
    return msg.payload.decode() * 3


@pytest.mark.kafka
def test_consumer_without_user_context(topics, consumer, message):
    with consumer({config.consumer_topic: None}) as data:
        write_to_topic(config.servers, config.consumer_topic, message.payload, message.headers)
        msg = data.get(timeout=30)

    assert msg.payload == message.payload


@pytest.mark.kafka
def test_consumer_with_user_context(topics, consumer, message):
    user_context = UserContext()
    user_data = {"info": {"org": [1, 2, 3]}}

    with consumer({config.consumer_topic: None}, user_context) as data:
        write_to_topic(
            config.servers,
            config.consumer_topic,
            message.payload,
            {**message.headers, "user": json.dumps(user_data)},
        )
        data.get(timeout=30)

    assert user_context.get() == user_data


@pytest.mark.kafka
def test_consumer__handling_failed__message_was_sent_to_dlx(topics, consumer, message):
    with consumer({config.consumer_topic: None}, raise_exception=True) as data:
        write_to_topic(config.servers, config.consumer_topic, message.payload, message.headers)
        msgs = [data.get(timeout=30) for _ in range(3)]

        key, failed_msg, _ = read_from_topic(config.servers, "test_dlx_group_id", config.dlx_topic)

    assert msgs[-1].headers["x-retry-count"] == 3
    assert failed_msg == message.payload


@pytest.mark.kafka
def test_consumer__consumer_subscribes_on_two_topics(topics, consumer, message):
    with consumer(
        {
            config.consumer_topic: decode_message,
            config.consumer_topic2: increase_message,
        }
    ) as data:
        write_to_topic(config.servers, config.consumer_topic, message.payload, message.headers)
        write_to_topic(config.servers, config.consumer_topic2, message.payload, message.headers)
        msgs = [data.get(timeout=30) for _ in range(2)]

    expected_messages = [decode_message(message), increase_message(message)]
    msgs.sort()
    expected_messages.sort()

    assert msgs == expected_messages
