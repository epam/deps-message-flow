import json

import pytest

import tests.integration.deps_kafka.config as config
from tests.integration.deps_kafka.kafka_utils import UserContext, read_from_topic


@pytest.mark.kafka
def test_producer_without_user_context(topics, producer, message):
    producer.send(config.producer_topic, message)

    key, msg, _ = read_from_topic(config.servers, "test-group-producer", config.producer_topic)
    assert key.decode() == json.loads(message.payload)["document_id"]
    assert msg == message.payload


@pytest.mark.kafka
def test_producer_with_user_context(topics, client, producer, message):
    user_context = UserContext()
    client.user_context = user_context
    user_data = {"info": {"org": [1, 2, 3]}, "organisation": "event_org"}
    user_context.set(user_data)

    producer.send(config.producer_topic, message)

    *_, headers = read_from_topic(config.servers, "test-group-producer", config.producer_topic)
    assert json.loads(dict(headers)["user"]) == user_data
