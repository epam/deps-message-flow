from contextvars import ContextVar

import pytest
from deps_asb.client import ASBClient
from deps_asb.config import ASBSettings
from deps_asb.consumer import ASBConsumer
from deps_asb.producer import ASBProducer

from deps_message_flow.messaging.common.message import Message
from tests.integration.deps_asb.utils import (
    CHANNEL,
    CHANNEL2,
    CONNECTION_STRING,
    HEADERS,
    PAYLOAD,
    RETRY_COUNT,
    SUB_NAME,
    TOPIC_NAME,
    ConcurrentConsumer,
    UserContext,
)


@pytest.fixture
def asb_settings():
    return ASBSettings(
        topic_name=TOPIC_NAME,
        topic_size=1024,
        default_message_ttl=60,
        topic_delete_on_idle=300,
        subscription_delete_on_idle=300,
        lock_duration=5,
        max_delivery_count=RETRY_COUNT,
        dead_lettering_on_message_expiration=False,
        dead_queue=None,
    )


@pytest.fixture
def asb_client(asb_settings):
    client = ASBClient(connection_string=CONNECTION_STRING, asb_settings=asb_settings)
    client.create_topic(asb_settings.topic_name)
    client.create_subscription(asb_settings.topic_name, SUB_NAME)
    client._update_rule(asb_settings.topic_name, SUB_NAME, "1=1")
    yield client
    client.close()


@pytest.fixture
def asb_producer(asb_client, asb_settings):
    yield ASBProducer(client=asb_client, topic_name=asb_settings.topic_name)


@pytest.fixture
def asb_consumer(asb_client, asb_settings):
    consumer = ConcurrentConsumer(
        ASBConsumer(client=asb_client, topic_name=asb_settings.topic_name),
        {
            CHANNEL,
            CHANNEL2,
        },
        SUB_NAME,
    )
    yield consumer
    consumer.kill()


@pytest.fixture
def message():
    yield Message(payload=PAYLOAD, headers=HEADERS)


@pytest.fixture
def user_context():
    context = ContextVar("user_context")
    yield context
    context.set(None)


@pytest.fixture
def custom_user_context():
    context = UserContext()
    yield context
    context.clear()
