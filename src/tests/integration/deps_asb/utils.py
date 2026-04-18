import json
from multiprocessing import Manager, Process
from os import environ

import pytest
from azure.servicebus import ServiceBusClient, ServiceBusMessage

CONNECTION_STRING = environ.get("ASB_CONNECTION_STRING")
TOPIC_NAME = "deps_asb_test_topic"
SUB_NAME = "deps_asb_test_sub"
PAYLOAD = b"test data"
HEADERS = {"header": "content"}
RECEIVED_HEADERS = {"x-retry-count": 1, **HEADERS}
USER_CONTEXT_DATA = {"user": {"name": "user"}}
CHANNEL = "channel"
CHANNEL2 = "channel2"
TYPE = "type"
TYPE2 = "type2"
RETRY_COUNT = 2


def skipper(test):
    return pytest.mark.skipif(
        CONNECTION_STRING is None,
        reason="Connection string for Azure Service Bus is not set",
    )(test)


def read_data_from_subscription(topic_name, sub_name, message_count=1):
    messages = []
    with ServiceBusClient.from_connection_string(CONNECTION_STRING) as client:
        with client.get_subscription_receiver(topic_name, sub_name) as receiver:
            for message in receiver.receive_messages(max_message_count=message_count, max_wait_time=10):
                messages.append(message)
                receiver.complete_message(message)

    return messages


def publish_message(topic_name, payload, headers, channel=CHANNEL, extra_headers=None, _type=None):
    extra_headers = extra_headers or {}
    with ServiceBusClient.from_connection_string(CONNECTION_STRING) as client:
        with client.get_topic_sender(topic_name) as sender:
            body = json.dumps({"payload": payload.decode(), "headers": {**headers, **extra_headers}})
            sender.send_messages(ServiceBusMessage(body, application_properties={"channel": channel, "type": _type}))


def publish_message_handler(producer, channel, message):
    producer.send(channel, message)


class ConcurrentConsumer(Process):
    def __init__(self, consumer, channels, sub_name):
        super().__init__()
        self._consumer = consumer
        self._channels = channels
        self._sub_name = sub_name

        self._messages = Manager().list()
        self._user_context = None
        self._error = None

    @property
    def messages(self) -> list:
        return list(self._messages)

    def set_user_context(self, user_context):
        self._user_context = user_context

    def set_handler_error(self, error):
        self._error = error

    def run(self) -> None:
        if self._user_context:
            self._consumer._subscription._client.user_context = self._user_context

        self._consumer.subscribe(self._channels, self._handler, queue=self._sub_name)
        self._consumer.start_consuming()

    def _handler(self, message) -> None:
        self._messages.append(message)
        if self._error:
            raise self._error


class UserContext:
    def __init__(self):
        self._value = Manager().Value(dict, {})

    def set(self, value):
        self._value.set(value)

    def get(self):
        return self._value.get()

    def clear(self):
        self._value.set({})
