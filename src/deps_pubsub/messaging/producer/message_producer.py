import abc

from deps_pubsub.messaging.common import IMessage


class IMessageProducer(abc.ABC):
    @abc.abstractmethod
    def send(self, destination: str, message: IMessage) -> None:
        pass
