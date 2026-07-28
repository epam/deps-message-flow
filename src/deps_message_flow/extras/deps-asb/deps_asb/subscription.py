import logging
from dataclasses import dataclass
from functools import cached_property
from types import MethodType
from typing import Callable, Dict, Generator, List, Optional, Set, Union

from deps_asb.amqp_data import AMQPData
from deps_asb.client import ASBClient

from deps_message_flow.commands.consumer import CommandDispatcher
from deps_message_flow.commands.consumer.command_handler import CommandHandler
from deps_message_flow.events.subscriber import DomainEventDispatcher
from deps_message_flow.events.subscriber.domain_event_handler import DomainEventHandler
from deps_message_flow.messaging.common.message import Message


@dataclass
class Binding:
    channel: str
    handler: Callable
    queue: Optional[str]

    @cached_property
    def supported_types(self) -> List[str]:
        allowed_classes = (
            DomainEventDispatcher,
            CommandDispatcher,
        )
        if not isinstance(self.handler, MethodType) or not isinstance(self.handler.__self__, allowed_classes):
            return []

        handlers = self.handler.__self__.handlers

        return [self._get_handler_cls(handler) for handler in handlers]

    @staticmethod
    def _get_handler_cls(handler: Union[CommandHandler, DomainEventHandler]) -> str:
        if isinstance(handler, CommandHandler):
            return handler.command_class.__name__
        elif isinstance(handler, DomainEventHandler):
            return handler.event_class.__name__

        raise ValueError("Invalid handler")


class BindingAggregator:
    def __init__(self, bindings: List[Binding], custom_subscription_name: Optional[str]):
        self._bindings = bindings
        self._custom_subscription_name = custom_subscription_name

    def add_binding(self, binding: Binding) -> None:
        self._bindings.append(binding)

    @classmethod
    def from_binding(cls, binding: Binding, custom_subscription_name: Optional[str]) -> "BindingAggregator":
        return cls([binding], custom_subscription_name)

    @property
    def is_bound(self) -> bool:
        return bool(self._bindings)

    @property
    def handlers(self) -> Dict[str, Callable]:
        return {binding.channel: binding.handler for binding in self._bindings}

    @property
    def subscription(self) -> str:
        queues = sorted(set(binding.queue for binding in self._bindings))
        if not any(queues):
            raise ValueError("At least one binding should have a queue")

        if self._custom_subscription_name:
            return self._custom_subscription_name

        return "_and_".join(queue.lower() for queue in queues if queue)

    def rule_expression(self, filter_by_channel: bool = True) -> str:
        supported_types: Set[Optional[str]] = set(
            sorted(sum((binding.supported_types for binding in self._bindings), list()))
        )

        if not all(binding.supported_types for binding in self._bindings):
            supported_types.add(None)

        supported_types_expression = " OR ".join(
            f"type = '{supported_type}'" if supported_type else "type = null" for supported_type in supported_types
        )

        channels_expression = None
        if filter_by_channel:
            channels = sorted(set(binding.channel for binding in self._bindings))
            channels_expression = " OR ".join(f"channel = '{channel}'" for channel in channels)

        if channels_expression:
            return f"({supported_types_expression}) AND ({channels_expression})"
        else:
            return supported_types_expression


class ASBSubscription:
    def __init__(
        self,
        client: ASBClient,
        topic_name: str,
        *,
        logger: Optional[logging.Logger] = None,
    ):
        self._client = client
        self._topic_name = topic_name
        self._logger = logger or logging.getLogger(__name__)
        self._binding_aggregator: Optional[BindingAggregator] = None

    def bind(self, binding: Binding, custom_subscription_name: Optional[str]) -> None:
        if self._binding_aggregator:
            self._binding_aggregator.add_binding(binding)
        else:
            self._binding_aggregator = BindingAggregator.from_binding(binding, custom_subscription_name)

    def start_consuming(self) -> None:
        if not self._binding_aggregator or not self._binding_aggregator.is_bound:
            raise ValueError("Bindings are not set")

        self._prepare_subscription()

        messages: Generator[Optional[AMQPData], bool, None] = self._client.receive_messages(
            self._topic_name, self._binding_aggregator.subscription
        )
        for amqp_data in messages:
            if not amqp_data:
                self._logger.warning("Got empty amqp_data from ASBClient")
                continue

            if amqp_data.channel not in self._binding_aggregator.handlers:
                # If plugin can't process this type of message, it should be skipped.
                messages.send(True)
            else:
                handler = self._binding_aggregator.handlers[amqp_data.channel]
                try:
                    handler(Message(payload=amqp_data.payload, headers=amqp_data.headers))  # type: ignore
                except Exception as err:
                    self._logger.exception("Handling message was failed", exc_info=err)
                    messages.send(False)
                else:
                    messages.send(True)

    def _prepare_subscription(self):
        self._client.create_topic(topic_name=self._topic_name)
        self._client.create_subscription(
            topic_name=self._topic_name,
            subscription_name=self._binding_aggregator.subscription,
            rule_expression=self._binding_aggregator.rule_expression(self._client.filter_by_channel),
        )


class ASBNoPreparationSubscription(ASBSubscription):
    def _prepare_subscription(self) -> None:
        ...
