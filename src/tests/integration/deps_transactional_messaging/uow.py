from typing import List

from sqlalchemy.engine import Connection, NestedTransaction
from transactional_messaging import ConnectionProvider

from deps_message_flow.interfaces import IUoW


class DummyUoW(IUoW):
    def __init__(self, connection_provider: ConnectionProvider):
        self._connection_provider = connection_provider

        self._transactions: List[NestedTransaction] = []

    @property
    def _connection(self) -> Connection:
        return self._connection_provider()

    @property
    def _transaction(self) -> NestedTransaction:
        return self._transactions[-1]

    def commit(self) -> None:
        self._transaction.commit()

    def rollback(self) -> None:
        self._transaction.rollback()

    def open_transaction(self) -> None:
        t = self._connection.begin_nested()
        self._transactions.append(t)

    def close_transaction(self) -> None:
        self._transaction.rollback()
        self._transactions.pop()
