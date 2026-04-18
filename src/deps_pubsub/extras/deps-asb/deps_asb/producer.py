#
# Copyright © 2021 EPAM Systems, Inc. All Rights Reserved. All information contained herein is, and remains the
# property of EPAM Systems, Inc. and/or its suppliers and is protected by international intellectual
# property law. Dissemination of this information or reproduction of this material is strictly forbidden,
# unless prior written permission is obtained from EPAM Systems, Inc
#
from typing import Optional

from deps_asb.amqp_data import AMQPData
from deps_asb.client import ASBClient

from deps_pubsub.commands.common import CommandMessageHeaders
from deps_pubsub.events.common import EventMessageHeaders
from deps_pubsub.messaging.common import IMessage
from deps_pubsub.messaging.producer import IMessageProducer


class ASBProducer(IMessageProducer):
    def __init__(self, client: ASBClient, *, topic_name: str):
        self._client = client
        self._topic_name = topic_name

    def send(self, destination: str, message: IMessage) -> None:
        self._client.publish_message(
            self._topic_name,
            AMQPData(
                payload=message.payload,
                headers=message.headers,
                channel=destination,
                type=self._get_message_type(message),
            ),
        )

    @staticmethod
    def _get_message_type(message: IMessage) -> Optional[str]:
        if EventMessageHeaders.EVENT_TYPE in message.headers:
            return message.get_required_header(EventMessageHeaders.EVENT_TYPE)
        elif CommandMessageHeaders.COMMAND_TYPE in message.headers:
            return message.get_required_header(CommandMessageHeaders.COMMAND_TYPE)

        return None
