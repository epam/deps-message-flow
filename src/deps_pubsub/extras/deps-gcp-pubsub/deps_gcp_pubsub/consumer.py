#
# Copyright © 2021 EPAM Systems, Inc. All Rights Reserved. All information contained herein is, and remains the
# property of EPAM Systems, Inc. and/or its suppliers and is protected by international intellectual
# property law. Dissemination of this information or reproduction of this material is strictly forbidden,
# unless prior written permission is obtained from EPAM Systems, Inc
#

import json
import logging
from contextlib import ExitStack
from typing import Any, Callable, Dict, Optional, Set

from google.api_core.exceptions import AlreadyExists
from google.cloud.pubsub_v1 import SubscriberClient
from google.cloud.pubsub_v1.subscriber.exceptions import AcknowledgeError
from google.cloud.pubsub_v1.subscriber.message import Message as GCPMessage
from google.cloud.pubsub_v1.types import DeadLetterPolicy, ExpirationPolicy, RetryPolicy

from deps_pubsub.messaging.common.message import Message
from deps_pubsub.messaging.consumer import IMessageConsumer

from .client import GooglePubSubClient
from .subscription import Subscription

__all__ = ["GooglePubSubConsumer"]


class GooglePubSubConsumer(IMessageConsumer):
    def __init__(
        self,
        client: GooglePubSubClient,
    ) -> None:
        self._client = client
        self._settings = self._client.settings

        self._logger = logging.getLogger(self.__class__.__name__)

    def subscribe(self, channels: Set[str], handler: Any, *, queue: Optional[str] = None) -> None:
        for channel in channels:
            self._subscribe(topic=channel, handler=handler)

    def message_handler(self, gcp_message: GCPMessage) -> None:
        try:
            headers = dict(gcp_message.attributes)

            if self._client.user_context:
                user_headers = json.loads(headers.pop("user", "{}"))
                self._client.user_context.set(user_headers)

            aggregate = self._settings.topic_prefix + headers["event-aggregate-type"]
            handler = self._get_handler_by_aggregate(aggregate)

            message = Message(payload=gcp_message.data, headers=headers)
            handler(message)

            gcp_message.ack()
            self._logger.info(f"Message with correlation id: '{gcp_message.message_id}' was successful handled")
        except AcknowledgeError as e:
            self._logger.warning(f"Ack message failed with error '{e.error_code}'")
        except Exception:
            gcp_message.nack()
            self._logger.warning(
                f"Message with correlation id: '{gcp_message.message_id}' was not handled."
                f"Delivery attempts: {gcp_message.delivery_attempt}",
            )

    def start_consuming(self) -> None:
        if not self._client.subscriptions:
            raise ValueError("Subscriptions are not set")

        for subscription in self._client.subscriptions:
            topic_subscriber = SubscriberClient(credentials=self._client.credentials)
            streaming_pull_subscriber_future = topic_subscriber.subscribe(
                subscription=subscription.name,
                callback=self.message_handler,
            )

            subscription.streaming_pull_future = streaming_pull_subscriber_future
            subscription.subscriber = topic_subscriber

        self._logger.info("Listening for messages ...")

        with ExitStack() as stack:
            for subscription in self._client.subscriptions:
                stack.enter_context(subscription.subscriber)
            try:
                for subscription in self._client.subscriptions:
                    subscription.streaming_pull_future.result()
            except Exception as e:
                self._logger.warning(f"Getting messages from subscriptions failed with error '{e}'")

    def _subscribe(self, topic: str, handler: Callable) -> None:
        expiration_policy = ExpirationPolicy()
        retry_policy = RetryPolicy()

        topic = self._settings.topic_prefix + topic
        self._client.create_topic(topic)

        dead_letter_topic = self._settings.dead_letter_prefix + topic
        self._client.create_topic(dead_letter_topic)

        dead_letter_policy = DeadLetterPolicy(
            dead_letter_topic=self._get_topic_path(dead_letter_topic),
            max_delivery_attempts=self._settings.max_delivery_attempts,
        )

        topic_subscription = self._client.base_consumer.subscription_path(
            project=self._settings.project_id,
            subscription=self._get_subscription_name(topic),
        )

        self._create_subscription(
            topic=topic,
            subscription_path=topic_subscription,
            dead_letter_policy=dead_letter_policy,
            expiration_policy=expiration_policy,
        )

        self._client.subscriptions.append(
            Subscription(name=topic_subscription, aggregate=topic, handler=handler),
        )

        dead_letter_topic_subscription = self._client.base_consumer.subscription_path(
            project=self._settings.project_id,
            subscription=self._settings.dead_letter_prefix + self._get_subscription_name(topic),
        )
        self._create_subscription(
            topic=dead_letter_topic,
            subscription_path=dead_letter_topic_subscription,
            retry_policy=retry_policy,
        )

        if self._settings.process_dead_letter_topics:
            self._client.subscriptions.append(
                Subscription(name=dead_letter_topic_subscription, aggregate=topic, handler=handler),
            )

    def _create_subscription(
        self,
        topic: str,
        subscription_path: str,
        dead_letter_policy: Optional[DeadLetterPolicy] = None,
        expiration_policy: Optional[ExpirationPolicy] = None,
        retry_policy: Optional[RetryPolicy] = None,
    ) -> None:
        subscription_request: Dict[str, Any] = {
            "name": subscription_path,
            "topic": self._get_topic_path(topic),
            "ack_deadline_seconds": self._settings.ack_deadline_seconds,
            "enable_message_ordering": self._settings.enable_message_ordering,
        }

        if dead_letter_policy is not None:
            subscription_request["dead_letter_policy"] = dead_letter_policy

        if expiration_policy is not None:
            subscription_request["expiration_policy"] = expiration_policy

        if retry_policy is not None:
            subscription_request["retry_policy"] = retry_policy

        try:
            self._client.base_consumer.create_subscription(request=subscription_request)
        except AlreadyExists:
            pass

    def _get_handler_by_aggregate(self, aggregate: str) -> Callable:
        return next(
            subscription.handler for subscription in self._client.subscriptions if subscription.aggregate == aggregate
        )

    def _get_topic_path(self, topic: str) -> str:
        return self._client.base_consumer.topic_path(self._settings.project_id, topic)

    def _get_subscription_name(self, topic: str) -> str:
        return self._settings.subscription + "-" + topic
