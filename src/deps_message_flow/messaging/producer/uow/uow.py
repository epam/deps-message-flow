import threading
from typing import List, Tuple

from deps_message_flow.messaging.common import IMessage
from deps_message_flow.messaging.producer import IMessageProducer

from .interfaces import IMessageUoW

MessageInfo = Tuple[str, IMessage]


class MessageUoW(IMessageUoW):
    def __init__(
        self,
        message_producer: IMessageProducer,
    ):
        self.message_producer = message_producer

        self._registry = threading.local()

    def open_transaction(self) -> None:
        messages: List[MessageInfo] = []
        self._messages_stack.append(messages)

    def close_transaction(self) -> None:
        self._messages_stack.pop()

    def commit(self) -> None:
        if not self._messages_stack:
            raise RuntimeError("Cannot commit without any opened transactions")

        if len(self._messages_stack) == 1:
            self._produce_messages()

        else:
            last_transaction_messages = self._messages_stack[-1]
            prelast_transaction_messages = self._messages_stack[-2]

            prelast_transaction_messages.extend(last_transaction_messages)

        self._messages.clear()

    def rollback(self) -> None:
        self._messages.clear()

    def add_message(self, destination: str, message: IMessage) -> None:
        self._messages.append((destination, message))

    @property
    def _messages_stack(self) -> List[List[MessageInfo]]:
        if not getattr(self._registry, "messages_stack", False):
            self._registry.messages_stack = []

        return self._registry.messages_stack

    @property
    def _messages(self) -> List[MessageInfo]:
        if not self._messages_stack:
            raise RuntimeError("No opened transactions yet")

        return self._messages_stack[-1]

    def _produce_messages(self) -> None:
        for dest, message in self._messages:
            self.message_producer.send(
                destination=dest,
                message=message,
            )
