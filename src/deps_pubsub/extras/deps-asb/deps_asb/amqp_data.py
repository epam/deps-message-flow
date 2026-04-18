#
# Copyright © 2021 EPAM Systems, Inc. All Rights Reserved. All information contained herein is, and remains the
# property of EPAM Systems, Inc. and/or its suppliers and is protected by international intellectual
# property law. Dissemination of this information or reproduction of this material is strictly forbidden,
# unless prior written permission is obtained from EPAM Systems, Inc
#

import json
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha1
from typing import Any, Dict, Optional, cast

from azure.servicebus import ServiceBusMessage, ServiceBusReceivedMessage

from deps_pubsub.events.common.event_message_headers import EventMessageHeaders


@dataclass
class AMQPData:
    payload: bytes
    headers: Dict[Any, Any]
    channel: str
    type: Optional[str] = None
    id: Optional[str] = None

    def __post_init__(self):
        if not self.id:
            self.id = sha1((self.payload.decode() + str(datetime.utcnow().time())).encode()).hexdigest()

    @classmethod
    def from_message(cls, message: ServiceBusReceivedMessage) -> "AMQPData":
        deserialized_data = json.loads(str(message))
        data = cls(
            payload=deserialized_data["payload"].encode(),
            headers=deserialized_data["headers"],
            type=message.subject,
            channel=cast(Dict[bytes, bytes], message.application_properties)[b"channel"].decode(),
            id=message.correlation_id,
        )
        data.retry_count = (message.delivery_count or 0) + 1

        return data

    def to_message(self) -> ServiceBusMessage:
        return ServiceBusMessage(
            body=json.dumps(dict(payload=self.payload.decode(), headers=self.headers)),
            subject=self.type,
            correlation_id=self.id,
            application_properties=self.application_properties,
        )

    @property
    def user_credentials(self) -> Any:
        return self.headers.get("user", {})

    @user_credentials.setter
    def user_credentials(self, credentials: Dict[Any, Any]) -> None:
        self.headers["user"] = credentials

    @property
    def application_properties(self) -> Dict[str, Any]:
        return dict(type=self.type, channel=self.channel)

    @property
    def retry_count(self) -> int:
        return self.headers.get("x-retry-count", 0)

    @retry_count.setter
    def retry_count(self, count: int) -> None:
        self.headers["x-retry-count"] = count

    @property
    def tenant(self) -> Any:
        return self.headers.get("x-tenant")

    @tenant.setter
    def tenant(self, tenant: str) -> None:
        self.headers[EventMessageHeaders.TENANT] = tenant
