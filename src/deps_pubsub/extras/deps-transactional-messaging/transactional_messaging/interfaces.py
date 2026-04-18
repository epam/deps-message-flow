from abc import ABC, abstractmethod
from typing import Iterable

from transactional_messaging.dtos import MessageInfo, MessagePk


class IMessageRepository(ABC):
    @abstractmethod
    def insert(self, message: MessageInfo) -> None:
        pass

    @abstractmethod
    def remove(self, pk: MessagePk) -> None:
        pass

    @abstractmethod
    def get_all(self) -> Iterable[MessageInfo]:
        pass
