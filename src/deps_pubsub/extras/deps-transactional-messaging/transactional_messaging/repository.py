from typing import Iterable

from sqlalchemy.engine import Connection
from sqlalchemy.sql import text
from transactional_messaging.dtos import ConnectionProvider, MessageInfo, MessagePk
from transactional_messaging.interfaces import IMessageRepository
from transactional_messaging.mappers import (
    build_message_from_row,
    build_row_from_message,
)


class MessageRepository(IMessageRepository):
    def __init__(self, connection_provider: ConnectionProvider):
        self._connection_provider = connection_provider

    @property
    def _connection(self) -> Connection:
        return self._connection_provider()

    def insert(self, message: MessageInfo) -> None:
        query = text(
            "INSERT INTO message_outbox (destination, payload, headers) VALUES (:destination, :payload, :headers)"
        )
        row = build_row_from_message(message)

        self._connection.execute(query, row)

    def remove(self, pk: MessagePk) -> None:
        query = text("DELETE FROM message_outbox WHERE pk = :pk")

        self._connection.execute(query, {"pk": pk})

    def get_all(self) -> Iterable[MessageInfo]:
        query = text("SELECT * FROM message_outbox")

        # The flag "stream_results" is currently understood only by the psycopg2, mysqldb and pymysql dialects
        row_stream = self._connection.execution_options(stream_results=True).execute(query)

        return (build_message_from_row(row) for row in row_stream)
