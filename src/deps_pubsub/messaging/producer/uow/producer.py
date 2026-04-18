from deps_pubsub.messaging.common import IMessage
from deps_pubsub.messaging.producer import IMessageProducer

from .interfaces import IMessageUoW


class MessageUoWProducer(IMessageProducer):
    def __init__(self, uow: IMessageUoW) -> None:
        self._uow = uow

    def send(self, destination: str, message: IMessage) -> None:
        with self._uow:
            self._uow.add_message(
                destination=destination,
                message=message,
            )

            self._uow.commit()
