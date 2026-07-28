import json
import logging
from contextvars import ContextVar
from functools import partial
from typing import Any, Callable, Dict, List, Optional, Set

from deps_gps.config import GCPPubSubSettings
from google.api_core.exceptions import AlreadyExists, NotFound
from google.cloud.pubsub_v1 import PublisherClient, SubscriberClient
from google.cloud.pubsub_v1.subscriber.futures import StreamingPullFuture
from google.pubsub_v1.types import PubsubMessage

from deps_message_flow.events.common.event_message_headers import EventMessageHeaders
from deps_message_flow.messaging.common import IMessage, Message


class GCPPubSubClient:
    def __init__(self, settings: GCPPubSubSettings, logger: Optional[logging.Logger] = None):
        self._subscriber_client = SubscriberClient()
        self._publisher_client = PublisherClient()
        self._settings = settings
        self._subscriptions_future: List[Any] = []
        self._logger = logger or logging.getLogger(__name__)
        self._user_context: Optional[ContextVar[Dict[str, Any]]] = None

    @property
    def user_context(self) -> Optional[ContextVar[Dict[str, Any]]]:
        return self._user_context

    @user_context.setter
    def user_context(self, context: ContextVar[Dict[str, Any]]) -> None:
        self._user_context = context

    def subscribe(self, channels: Set[str], message_handler: Callable) -> None:
        message_callback_handler = partial(self._callback_handler, message_handler)

        for channel in channels:
            subscription_path = self._get_subscription_path(channel)
            streaming_pull_future = self._subscriber_client.subscribe(
                subscription_path, callback=message_callback_handler
            )
            streaming_pull_future.add_done_callback(self._error_message_handler)
            self._subscriptions_future.append(streaming_pull_future)

    def start_receiving(self) -> None:
        while True:
            if not self._subscriber_client:
                break

    def publish(self, topic_name: str, message_data: IMessage) -> None:
        publish_futures = self._publisher_client.publish(
            self._get_topic_path(topic_name),
            data=message_data.payload,
            headers=self._prepare_message(message_data),
        )
        publish_futures.result()

    def close(self) -> None:
        for subscription in self._subscriptions_future:
            subscription.cancel()
        self._publisher_client.stop()
        self._subscriber_client.close()
        self._subscriber_client = None
        self._publisher_client = None

    def create_topic(self, topic_name: str) -> None:
        try:
            self._publisher_client.create_topic(request={"name": self._get_topic_path(topic_name)})
        except AlreadyExists:
            self._logger.info(
                "The Topic name %s already exist for project id %s",
                topic_name,
                self._settings.project_id,
            )

    def create_subscription(
        self,
        topic_name: str,
        subscription_name: str,
        subscription_filter: Optional[str] = None,
    ) -> None:
        try:
            request = self._create_subscription_request(
                self._get_subscription_path(subscription_name),
                self._get_topic_path(topic_name),
                subscription_filter,
            )

            self._subscriber_client.create_subscription(request=request)
        except AlreadyExists:
            self._logger.info(
                "The Subscription name %s already exist for topic %s ",
                subscription_name,
                topic_name,
            )

    def delete_subscription(self, subscription_id: str) -> None:
        try:
            self._subscriber_client.delete_subscription(
                request={"subscription": self._get_subscription_path(subscription_id)}
            )
        except NotFound:
            pass

    def _get_subscription_path(self, sub_name: str) -> str:
        return self._subscriber_client.subscription_path(self._settings.project_id, sub_name)

    def _get_topic_path(self, topic_name: str) -> str:
        return self._publisher_client.topic_path(self._settings.project_id, topic_name)

    def _create_subscription_request(
        self, subscription_path: str, topic_path: str, sub_filter: Optional[str]
    ) -> Dict[str, Any]:
        subscription_request: Dict[str, Any] = {
            "name": subscription_path,
            "topic": topic_path,
        }
        if self._settings.enable_message_ordering:
            subscription_request["enable_message_ordering"] = True

        if sub_filter:
            subscription_request["filter"] = sub_filter

        if self._settings.enable_exactly_once_delivery:
            subscription_request["enable_exactly_once_delivery"] = True

        return subscription_request

    def _prepare_message(self, data: IMessage) -> str:
        if self.user_context is not None:
            user = self.user_context.get({})
            data.headers.update({"user": json.dumps(user)})
            if tenant := user.get("organisation"):
                data.headers.update({EventMessageHeaders.TENANT: tenant})

        return json.dumps(data.headers)

    def _callback_handler(self, handler: Callable, message_data: PubsubMessage):
        try:
            headers = json.loads(message_data.attributes["headers"])
            if self.user_context:
                self.user_context.set(headers.pop("user", "{}"))

            handler(Message(payload=message_data.data, headers=headers))
            message_data.ack()

            self._logger.debug(
                "Message with message id: %s was successful acknowledged",
                message_data.message_id,
            )
        except Exception as err:
            self._logger.error(
                "Message with message id: %s was not acknowledged. Error Message: %s",
                message_data.message_id,
                err,
            )
            message_data.nack()

    def _error_message_handler(self, message: StreamingPullFuture):
        self._logger.error("An exception while consuming the message. Error Message: %s", message)
