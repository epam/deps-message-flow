import os

import pytest
from transactional_messaging import MessageRepository

from .database import Database, DBDialect, DBDriver
from .uow import DummyUoW


@pytest.fixture
def database():
    yield Database(
        username=os.environ["DATABASE_USER"],
        password=os.environ["DATABASE_PASSWORD"],
        host=os.environ["DATABASE_HOST"],
        port=int(os.environ["DATABASE_PORT"]),
        database=os.environ["DATABASE_DB"],
        driver=DBDriver(os.environ["DATABASE_DRIVER"]),
        dialect=DBDialect(os.environ["DATABASE_DIALECT"]),
    )


@pytest.fixture
def connection_provider(database):
    with database.connect() as connection:
        transaction = connection.begin()

        def provider():
            return connection

        yield provider

        transaction.rollback()


@pytest.fixture
def message_repo(connection_provider):
    yield MessageRepository(connection_provider)


@pytest.fixture
def uow(connection_provider):
    yield DummyUoW(connection_provider)
