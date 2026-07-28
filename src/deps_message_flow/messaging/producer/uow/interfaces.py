from abc import abstractmethod

from deps_message_flow.interfaces import IUoW
from deps_message_flow.messaging.common import IMessage


class IMessageUoW(IUoW):
    @abstractmethod
    def add_message(self, destination: str, message: IMessage) -> None:
        pass
