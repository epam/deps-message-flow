#
# Copyright © 2021 EPAM Systems, Inc. All Rights Reserved. All information contained herein is, and remains the
# property of EPAM Systems, Inc. and/or its suppliers and is protected by international intellectual
# property law. Dissemination of this information or reproduction of this material is strictly forbidden,
# unless prior written permission is obtained from EPAM Systems, Inc
#

import json
import logging

from google.api_core.exceptions import NotFound

from deps_pubsub.events.common.event_message_headers import EventMessageHeaders
from deps_pubsub.messaging.common import IMessage
from deps_pubsub.messaging.producer import IMessageProducer

from .client import GooglePubSubClient

__all__ = ["GooglePubSubProducer"]


class GooglePubSubProducer(IMessageProducer):
    def __init__(
        self,
        client: GooglePubSubClient,
    ) -> None:
        self._client = client

        self._logger = logging.getLogger(self.__class__.__name__)

    def send(self, destination: str, message: IMessage) -> None:
        topic = self._client.settings.topic_prefix + destination

        if self._client.user_context is not None:
            user = self._client.user_context.get({})
            message.headers.update({"user": json.dumps(user)})
            if tenant := user.get("organisation"):
                message.headers.update({EventMessageHeaders.TENANT: tenant})

        try:
            self._send_message(topic, message)
        except NotFound:
            self._client.create_topic(topic)
            self._send_message(topic, message)

    def _send_message(self, topic: str, message: IMessage) -> None:
        publish_future = self._client.producer.publish(
            topic=self._client.producer.topic_path(self._client.settings.project_id, topic),
            data=message.payload,
            **message.headers,
        )
        message_id = publish_future.result()

        self._logger.info(f"Message with correlation id: '{message_id}' was published")
