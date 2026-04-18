#
# Copyright © 2021 EPAM Systems, Inc. All Rights Reserved. All information contained herein is, and remains the
# property of EPAM Systems, Inc. and/or its suppliers and is protected by international intellectual
# property law. Dissemination of this information or reproduction of this material is strictly forbidden,
# unless prior written permission is obtained from EPAM Systems, Inc
#
from typing import Optional

from transactional_messaging import IMessageRepository, MessageInfo, UserContextVar
from transactional_messaging.constants import TRANSACTIONAL_OUTBOX_AUTH_HEADER

from deps_pubsub.interfaces import IUoW
from deps_pubsub.messaging.common import IMessage
from deps_pubsub.messaging.producer import IMessageProducer


class TOProducer(IMessageProducer):
    def __init__(
        self,
        message_repo: IMessageRepository,
        uow: IUoW,
    ) -> None:
        self._repo = message_repo
        self._uow = uow

        self.user_context: Optional[UserContextVar] = None

    def send(self, destination: str, message: IMessage) -> None:
        message_info = MessageInfo(
            destination=destination,
            payload=message.payload,
            headers=message.headers.copy(),
        )

        self._save_user_creds_to_message(message_info)

        with self._uow:
            self._repo.insert(message_info)

            self._uow.commit()

    def _save_user_creds_to_message(self, message: MessageInfo) -> None:
        if self.user_context is None:
            return

        creds = self.user_context.get(None)
        message.headers[TRANSACTIONAL_OUTBOX_AUTH_HEADER] = creds
