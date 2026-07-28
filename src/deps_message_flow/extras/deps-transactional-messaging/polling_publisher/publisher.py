import logging
from time import sleep
from typing import Iterable, List, Optional, cast

from transactional_messaging import IMessageRepository, MessageInfo, UserContextVar
from transactional_messaging.constants import TRANSACTIONAL_OUTBOX_AUTH_HEADER

from deps_message_flow.interfaces import IUoW
from deps_message_flow.messaging.common import IMessage
from deps_message_flow.messaging.producer import IMessageProducer, MessageBuilder

logger = logging.getLogger(__name__)


class PollingPublisher:
    def __init__(
        self,
        repository: IMessageRepository,
        uow: IUoW,
        producer: IMessageProducer,
        polling_period: float = 1.0,
        batch_size: int = 1,
    ) -> None:
        self._uow = uow
        self._repo = repository
        self._producer = producer

        self._polling_period = polling_period
        self._batch_size = batch_size

        self._enabled = False

        self.user_context: Optional[UserContextVar] = None

    def run_polling(self):
        self._enabled = True

        while self._enabled:
            try:
                with self._uow:
                    try:
                        message_stream = self._repo.get_all()
                        for messages in self._generate_batches(message_stream):
                            self._handle_message_batch(messages)
                    finally:
                        self._uow.commit()

                sleep(self._polling_period)
            except Exception as err:
                logger.error(f"In time of polling error occured: {err}")

    def _generate_batches(self, message_stream: Iterable[MessageInfo]) -> Iterable[List[MessageInfo]]:
        message_batch = []
        for message in message_stream:
            message_batch.append(message)

            if len(message_batch) >= self._batch_size:
                yield message_batch
                message_batch = []

        if message_batch:
            yield message_batch

    def _handle_message_batch(self, messages: List[MessageInfo]) -> None:
        self._publish_messages(messages)
        self._remove_messages(messages)

    def _publish_messages(self, messages: List[MessageInfo]) -> None:
        for message_info in messages:
            self._load_user_creds_from_message(message_info)
            message = self._convert_message_info_to_message(message_info)
            self._producer.send(message_info.destination, message)

    def _load_user_creds_from_message(self, message: MessageInfo) -> None:
        if self.user_context is None:
            return

        creds = message.headers.pop(TRANSACTIONAL_OUTBOX_AUTH_HEADER, None)
        self.user_context.set(creds)

    def _remove_messages(self, messages: List[MessageInfo]) -> None:
        with self._uow:
            for message_info in messages:
                pk = cast(int, message_info.pk)
                self._repo.remove(pk)

            self._uow.commit()

    def _convert_message_info_to_message(self, message_info: MessageInfo) -> IMessage:
        return MessageBuilder(
            body=message_info.payload,
            headers=message_info.headers,
        ).build()

    def disable(self) -> None:
        self._enabled = False
