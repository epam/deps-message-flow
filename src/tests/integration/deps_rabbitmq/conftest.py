#
# Copyright © 2021 EPAM Systems, Inc. All Rights Reserved. All information contained herein is, and remains the
# property of EPAM Systems, Inc. and/or its suppliers and is protected by international intellectual
# property law. Dissemination of this information or reproduction of this material is strictly forbidden,
# unless prior written permission is obtained from EPAM Systems, Inc
#
from contextvars import ContextVar
from uuid import uuid4

import pytest
from deps_rabbitmq import RabbitMQConsumer, RabbitMQProducer

from tests.factories.message import MessageFactory
from tests.integration.deps_rabbitmq.utils import clear_rabbitmq

from .utils import (
    HOST,
    PORT,
    echo_callback,
    error_callback,
    make_client,
    make_consumer,
    set_envs,
)


@pytest.fixture
def environments():
    with set_envs(HOST, PORT):
        yield


@pytest.fixture
def test_message():
    return MessageFactory()


@pytest.fixture
def test_exchange():
    return "test-exchange"


@pytest.fixture
def test_queue():
    return "test-queue"


@pytest.fixture
def test_queue1():
    return "test-queue1"


@pytest.fixture
def test_queue2():
    return "test-queue2"


@pytest.fixture
def output_exchange():
    return "output-exchange"


@pytest.fixture
def output_queue():
    return "output-queue"


@pytest.fixture
def user1():
    user_context = ContextVar("user")
    user_creds = {
        "subject": uuid4().hex,
        "roles": [
            uuid4().hex,
        ],
        "organisation": [uuid4().hex],
        "token": uuid4().hex,
    }
    user_context.set(user_creds)
    return user_context


@pytest.fixture
def echo_consumer(user1, test_exchange, test_queue, output_exchange, environments):
    client = make_client(user_context=user1)
    callback = echo_callback(client=client, output_exchange=output_exchange)
    consumer = make_consumer(client=client, channel=test_exchange, queue=test_queue, callback=callback)
    try:
        yield consumer
    finally:
        clear_rabbitmq(client._consumer.get_channel(), test_exchange, test_queue)
        client.close()


@pytest.fixture
def echo_output_consumer(user1, output_exchange, output_queue, environments):
    client = make_client(user_context=user1)
    consumer = make_consumer(client=client, channel=output_exchange, queue=output_queue)
    try:
        yield consumer
    finally:
        clear_rabbitmq(client._consumer.get_channel(), output_exchange, output_queue)
        client.close()


@pytest.fixture
def error_consumer(user1, test_exchange, test_queue, environments):
    client = make_client(user_context=user1)
    consumer = make_consumer(client=client, channel=test_exchange, queue=test_queue, callback=error_callback())
    try:
        yield consumer
    finally:
        clear_rabbitmq(client._consumer.get_channel(), test_exchange, test_queue)
        client.close()


@pytest.fixture
def message_producer(user1, test_exchange, test_queue, environments):
    client = make_client(user_context=user1)
    producer = RabbitMQProducer(client)
    with set_envs(host=HOST, port=PORT):
        yield producer
