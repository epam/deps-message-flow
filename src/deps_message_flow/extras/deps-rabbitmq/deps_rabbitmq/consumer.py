from collections import defaultdict
from copy import deepcopy
from typing import TYPE_CHECKING, Any, Optional, Set

from deps_message_flow.messaging.consumer import IMessageConsumer

from .client import RabbitMQClient
from .group_handlers import Grouper, merge_handlers

if TYPE_CHECKING:
    from .new_consumer import RabbitMQConsumer as NewRabbitMQConsumer

__all__ = ["RabbitMQConsumer"]


class RabbitMQConsumer(IMessageConsumer):
    def __init__(self, client: RabbitMQClient) -> None:
        self._client = client
        self._consumer: "NewRabbitMQConsumer" = None
        self._queue: str = None
        self._handler_channels_mapping: defaultdict[Any, set[str]] = defaultdict(set)

    def subscribe(self, channels: Set[str], handler: Any, *, queue: Optional[str] = None) -> None:
        """
        It basically creates Subscription objects for underlying Consumer class.
        In client methods, this is called twice: in DomainEventMessageDispatcher bulder and in CommandMessageBuilder.
        Hence, we need this dict trick to not allow overwriting already created subscriptions.
        """
        self._handler_channels_mapping[handler].update(channels)
        if not self._consumer:
            self._consumer = self._client.get_consumer(queue=queue)
            self._queue = queue

    def start_consuming(self) -> None:
        """
        Collects subscriptions from all known consumers and starts consuming.
        """
        self.subscribe_to_handlers()
        self._client.start_consuming()

    def subscribe_to_handlers(self):
        """
        Should be called outside .subscribe method, because .subscribe can be called several times,
        and grouping function is a side effect, which modifies handlers. Running it on every subsctribe makes system
        less predictable.
        """
        handlers = Grouper(self._handler_channels_mapping).group_handlers_of_one_channel()
        for handler, channels in handlers.items():
            if channels:
                self._consumer.subscribe(channels=channels, handler=handler)
