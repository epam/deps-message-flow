#
# Copyright © 2021 EPAM Systems, Inc. All Rights Reserved. All information contained herein is, and remains the
# property of EPAM Systems, Inc. and/or its suppliers and is protected by international intellectual
# property law. Dissemination of this information or reproduction of this material is strictly forbidden,
# unless prior written permission is obtained from EPAM Systems, Inc
#
"""
Tests are isolated from each other. This means that at the beginning of each test,
the necessary objects, queues, etc, are created. At the end of each test, objects,
queues, etc., created for it, are deleted. That is done by using context managers.

Consumers are tested by creating separate processes in which they connect to the
broker and start consuming. The consumer receives the message from the broker,
handles it, and sends it to the output exchange.

Each test consists of the following steps:
- creation of consumer processes
- creating the resources necessary for the test
- sending a message to the message broker
- reading the results of message processing from the output exchange
- evaluation of test results
"""

import pytest

from .utils import background_consumer, consume_message, declare_exchange_and_queue


@pytest.mark.rabbitmq
def test__consumer_handles_message(
    user1,
    echo_consumer,
    echo_output_consumer,
    message_producer,
    test_exchange,
    test_message,
    output_exchange,
    output_queue,
):
    with background_consumer(echo_consumer):
        with declare_exchange_and_queue(echo_output_consumer):
            message_producer.send(destination=test_exchange, message=test_message)
            data = consume_message(
                consumer=echo_output_consumer, created_queue_name=f"{output_exchange}.{output_queue}"
            )

    assert test_message.payload.decode().upper() == data["body"].decode().upper()
    assert data["properties"].headers["x-user-creds"] == user1.get()


@pytest.mark.rabbitmq
def test__publisher_retries(user1, echo_output_consumer, message_producer, output_exchange, output_queue, test_message):
    with declare_exchange_and_queue(echo_output_consumer):
        message_producer.send(destination=output_exchange, message=test_message)
        data = consume_message(consumer=echo_output_consumer, created_queue_name=f"{output_exchange}.{output_queue}")

    assert test_message.payload.decode().upper() == data["body"].decode().upper()
    assert data["properties"].headers["x-user-creds"] == user1.get()


@pytest.mark.rabbitmq
def test__extra_headers_sent(
    user1,
    echo_consumer,
    echo_output_consumer,
    message_producer,
    test_exchange,
    test_message,
    output_exchange,
    output_queue,
):
    test_message.set_header("extra", "extra_test")

    with declare_exchange_and_queue(echo_output_consumer):
        message_producer.send(destination=output_exchange, message=test_message)
        data = consume_message(echo_output_consumer, created_queue_name=f"{output_exchange}.{output_queue}")
    assert test_message.payload.decode().upper() == data["body"].decode().upper()
    assert data["properties"].headers["extra"] == "extra_test"


@pytest.mark.rabbitmq
def test_send__exchange_not_declared__no_error(message_producer, test_message):
    message_producer.send(destination="not_declared_exchange", message=test_message)


@pytest.mark.rabbitmq
def test__one_consumer_failed_to_handle_message(
    user1,
    echo_consumer,
    echo_output_consumer,
    error_consumer,
    message_producer,
    test_exchange,
    test_message,
    output_exchange,
    output_queue,
):
    with background_consumer(echo_consumer), background_consumer(error_consumer):
        with declare_exchange_and_queue(echo_output_consumer):
            message_producer.send(destination=test_exchange, message=test_message)
            data = consume_message(echo_output_consumer, created_queue_name=f"{output_exchange}.{output_queue}")
    assert test_message.payload.decode().upper() == data["body"].decode().upper()


@pytest.mark.rabbitmq
def test__bad_message_sent_to_dlx(
    user1,
    error_consumer,
    message_producer,
    test_exchange,
    test_message,
    test_queue,
):
    with background_consumer(error_consumer):
        message_producer.send(destination=test_exchange, message=test_message)
        data = consume_message(error_consumer, created_queue_name=f"{test_exchange}.{test_queue}-dlx")

    assert test_message.payload.decode().upper() == data["body"].decode().upper()
    headers = data["properties"].headers
    assert headers["x-first-death-reason"] == "rejected"
    assert headers["x-first-death-exchange"] == test_exchange
    assert headers["x-first-death-queue"] == f"{test_exchange}.{test_queue}"
