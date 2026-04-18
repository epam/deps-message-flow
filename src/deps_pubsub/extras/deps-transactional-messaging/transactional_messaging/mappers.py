import base64
from json import dumps

from sqlalchemy.engine import RowProxy
from transactional_messaging.dtos import Json, MessageInfo


def build_message_from_row(row: RowProxy) -> MessageInfo:
    return MessageInfo(
        pk=row["pk"],
        destination=row["destination"],
        payload=base64.b64decode(row["payload"].encode()),
        headers=row["headers"],
    )


def build_row_from_message(message: MessageInfo) -> Json:
    return {
        "destination": message.destination,
        "payload": base64.b64encode(message.payload).decode(),
        "headers": dumps(message.headers),
    }
