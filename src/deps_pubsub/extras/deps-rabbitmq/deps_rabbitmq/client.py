#
# Copyright © 2021 EPAM Systems, Inc. All Rights Reserved. All information contained herein is, and remains the
# property of EPAM Systems, Inc. and/or its suppliers and is protected by international intellectual
# property law. Dissemination of this information or reproduction of this material is strictly forbidden,
# unless prior written permission is obtained from EPAM Systems, Inc
#
import logging
from contextvars import ContextVar
from typing import TYPE_CHECKING, Any, Dict, Iterable, Optional

from .factory import RabbitMQFactory
from .settings import RabbitMQSettings

ExtraHeaders = Optional[Dict[str, Any]]
DUMMY_USER: ContextVar[Dict[str, Any]] = ContextVar("dummy_user")
PRODUCER_CONSUMER_TYPE: str = "Anything could be here, because it's never used"

if TYPE_CHECKING:
    from .new_consumer import RabbitMQConsumer as NewRabbitMQConsumer
    from .new_producer import RabbitMQProducer as NewRabbitMQProducer

__all__ = ["RabbitMQClient"]


class RabbitMQClient:
    def __init__(
        self,
        dsn: str,
        *,
        settings: Optional[Dict[str, Any]] = None,
    ) -> None:
        settings = settings or {}
        self._settings = RabbitMQSettings(dsn, settings)

        self._logger = logging.getLogger(self.__class__.__name__)

        self._user_context: ContextVar[Dict[str, Any]] = DUMMY_USER

        self._producer: Optional["NewRabbitMQProducer"] = None
        self._consumer: "NewRabbitMQConsumer" = None

    def get_consumer(self, queue: str) -> "NewRabbitMQConsumer":
        if not self._consumer:
            self._consumer = RabbitMQFactory(user_context=self.user_context, consumer_type=queue).create_consumer()
        return self._consumer

    def get_producer(self) -> "NewRabbitMQProducer":
        if not self._producer:
            self._producer = RabbitMQFactory(
                user_context=self.user_context, consumer_type=PRODUCER_CONSUMER_TYPE
            ).create_producer()
        return self._producer

    @property
    def user_context(self) -> Optional[ContextVar[Dict[str, Any]]]:
        return self._user_context

    @user_context.setter
    def user_context(self, context: ContextVar[Dict[str, Any]]) -> None:
        self._user_context = context
        if self._consumer:
            self._consumer.set_user_context(self._user_context)

        if self._producer:
            self._producer.set_user_context(self._user_context)

    def close(self) -> None:
        if self._producer:
            self._producer.close()
        if self._consumer:
            self._consumer.close()

    def start_consuming(self) -> None:
        """
        Collects subscriptions from all known consumers and starts consuming.
        """
        self._consumer.set_user_context(self._user_context)
        self._consumer.start_consuming()
