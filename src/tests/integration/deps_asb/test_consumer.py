from unittest.mock import PropertyMock, patch

import pytest

from tests.integration.deps_asb.utils import (
    CHANNEL,
    CHANNEL2,
    HEADERS,
    PAYLOAD,
    RECEIVED_HEADERS,
    RETRY_COUNT,
    TOPIC_NAME,
    TYPE,
    TYPE2,
    USER_CONTEXT_DATA,
    publish_message,
    skipper,
)


@pytest.mark.asb
@skipper
def test_asb_consumer(asb_consumer):
    asb_consumer.start()
    publish_message(TOPIC_NAME, PAYLOAD, HEADERS)
    asb_consumer.join(10)

    assert len(asb_consumer.messages) == 1
    assert asb_consumer.messages[0].payload == PAYLOAD
    assert asb_consumer.messages[0].headers == RECEIVED_HEADERS


@pytest.mark.asb
@skipper
def test_asb_consumer_with_user_context(asb_consumer, custom_user_context):
    asb_consumer.set_user_context(custom_user_context)
    asb_consumer.start()
    publish_message(TOPIC_NAME, PAYLOAD, HEADERS, extra_headers=USER_CONTEXT_DATA)
    asb_consumer.join(10)

    assert custom_user_context.get() == USER_CONTEXT_DATA["user"]


@pytest.mark.asb
@skipper
def test_asb_consumer_with_retrying_messaging(asb_consumer):
    asb_consumer.set_handler_error(Exception)
    asb_consumer.start()
    publish_message(TOPIC_NAME, PAYLOAD, HEADERS)
    asb_consumer.join(10)

    assert len(asb_consumer.messages) == RETRY_COUNT
    assert asb_consumer.messages[-1].headers["x-retry-count"] == RETRY_COUNT


@pytest.mark.asb
@patch("deps_asb.subscription.BindingAggregator.rule_expression", new_callable=PropertyMock)
@skipper
def test_asb_consumer_with_type_filtering(rule_expression, asb_consumer):
    rule_expression.return_value = f"type = '{TYPE}' OR type = '{TYPE2}'"
    asb_consumer.start()
    publish_message(TOPIC_NAME, PAYLOAD, HEADERS, channel=CHANNEL)
    publish_message(TOPIC_NAME, PAYLOAD, HEADERS, channel=CHANNEL, _type=TYPE)
    publish_message(TOPIC_NAME, PAYLOAD, HEADERS, channel=CHANNEL2, _type=TYPE2)
    asb_consumer.join(20)

    assert len(asb_consumer.messages) == 2


@pytest.mark.asb
@skipper
def test_asb_consumer_with_channel_filtering(asb_consumer):
    asb_consumer.start()
    publish_message(TOPIC_NAME, PAYLOAD, HEADERS, channel=CHANNEL)
    publish_message(TOPIC_NAME, PAYLOAD, HEADERS, channel="UNKNOWN")
    asb_consumer.join(20)

    assert len(asb_consumer.messages) == 1
