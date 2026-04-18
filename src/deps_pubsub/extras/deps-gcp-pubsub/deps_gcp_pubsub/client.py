#
# Copyright © 2021 EPAM Systems, Inc. All Rights Reserved. All information contained herein is, and remains the
# property of EPAM Systems, Inc. and/or its suppliers and is protected by international intellectual
# property law. Dissemination of this information or reproduction of this material is strictly forbidden,
# unless prior written permission is obtained from EPAM Systems, Inc
#

import json
import logging
from contextvars import ContextVar
from typing import Any, Dict, List, Optional

from google.api_core.exceptions import AlreadyExists
from google.auth import default as application_default_credentials
from google.auth.credentials import Credentials
from google.cloud.pubsub_v1 import PublisherClient, SubscriberClient
from google.oauth2 import service_account

from .settings import GooglePubSubSettings
from .subscription import Subscription

__all__ = ["GooglePubSubClient"]


class GooglePubSubClient:
    def __init__(self, _, *, settings: Optional[GooglePubSubSettings] = None) -> None:
        self.settings = settings

        self._logger = logging.getLogger(self.__class__.__name__)
        self._credentials = self._get_credentials()

        self.producer = PublisherClient(credentials=self.credentials)
        self.base_consumer = SubscriberClient(credentials=self.credentials)

        self.subscriptions: List[Subscription] = []
        self.user_context: Optional[ContextVar[Dict[str, Any]]] = None

    @property
    def credentials(self) -> Credentials:
        return self._credentials

    def close(self) -> None:
        for subscription in self.subscriptions:
            subscription.streaming_pull_future.cancel()
            subscription.streaming_pull_future.result()
            subscription.subscriber.close()

        self.producer.stop()
        self.base_consumer.close()

    def create_topic(self, topic: str) -> None:
        try:
            topic_name = self.producer.topic_path(self.settings.project_id, topic)
            self.producer.create_topic(name=topic_name)
        except AlreadyExists:
            pass

    def _get_credentials(self) -> Credentials:
        if self.settings.service_account_info:
            self._logger.info("Getting credentials from service account info.")
            credentials = service_account.Credentials.from_service_account_info(
                json.loads(self.settings.service_account_info),
            )

        else:
            self._logger.info("Getting default credentials.")
            credentials, _ = application_default_credentials()

        return credentials
