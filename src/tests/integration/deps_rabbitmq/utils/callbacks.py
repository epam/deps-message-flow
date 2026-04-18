#
# Copyright © 2021 EPAM Systems, Inc. All Rights Reserved. All information contained herein is, and remains the
# property of EPAM Systems, Inc. and/or its suppliers and is protected by international intellectual
# property law. Dissemination of this information or reproduction of this material is strictly forbidden,
# unless prior written permission is obtained from EPAM Systems, Inc
#
import logging

from deps_rabbitmq.producer import RabbitMQProducer

from deps_pubsub.messaging.common import IMessage
from tests.factories.message import MessageFactory

logger = logging.getLogger(__name__)

__all__ = [
    "echo_callback",
    "result_sent_back_callback",
    "error_callback",
]


def echo_callback(*args, **kwargs):
    output_exchange, output_topic = (
        kwargs.get("output_exchange", "output-exchange"),
        kwargs.get("output_topic", "output.*"),
    )
    publisher = RabbitMQProducer(kwargs["client"])

    def callback(message: IMessage, *args, **kwargs):
        handled_message = MessageFactory(payload=message.payload.upper(), headers=message.headers)
        publisher.send(output_exchange, handled_message)

    return callback


def result_sent_back_callback(*args, **kwargs):
    publisher = RabbitMQProducer(kwargs["client"])

    def callback(message: IMessage, *args, **kwargs):
        headers = kwargs.get("headers")
        exchange = headers.get("result_exchange")
        handled_message = MessageFactory(message.payload.upper(), headers=headers)
        if exchange is not None:
            publisher.send(exchange, handled_message)

    return callback


def error_callback(*args, **kwargs):
    def callback(body: bytes, *args, **kwargs):
        raise Exception

    return callback
