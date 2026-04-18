from abc import abstractmethod

from deps_pubsub.interfaces import IUoW
from deps_pubsub.messaging.common import IMessage


class IMessageUoW(IUoW):
    @abstractmethod
    def add_message(self, destination: str, message: IMessage) -> None:
        pass
