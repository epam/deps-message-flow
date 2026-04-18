from contextvars import ContextVar
from threading import Thread, Timer
from time import sleep

import pytest
from polling_publisher import PollingPublisher
from transactional_messaging import MessageInfo, MessageRepository, UserContextVar
from transactional_messaging.constants import TRANSACTIONAL_OUTBOX_AUTH_HEADER

from tests.fakes import FakeMessageListProducer
from tests.integration.deps_transactional_messaging.uow import DummyUoW

SLEEP_TIME = 0.02


@pytest.fixture
def produced_messages():
    yield []


@pytest.fixture
def fake_producer(produced_messages):
    yield FakeMessageListProducer(produced_messages)


@pytest.fixture
def publisher(message_repo, uow, fake_producer):
    yield PollingPublisher(
        repository=message_repo,
        uow=uow,
        producer=fake_producer,
        polling_period=SLEEP_TIME / 2,
    )


@pytest.fixture
def repo(message_repo):
    yield message_repo


@pytest.fixture
def message_info():
    yield MessageInfo(
        destination="faraway",
        payload=b"[someting]",
        headers={"Autorisation": "token"},
    )


@pytest.mark.to
def test_polling_publisher_basic__message_produced(publisher, uow, repo, produced_messages, message_info):

    insert_and_pool_message(publisher, uow, repo, message_info)
    with uow:
        messages = list(repo.get_all())
        assert len(messages) == 0

    assert len(produced_messages) == 1

    destination, message = produced_messages[0]
    assert message_info.destination == destination
    assert message_info.payload == message.payload
    assert message_info.headers == message.headers


@pytest.mark.to
def test_polling_publisher_with_auth__user_context_set(publisher, uow, repo, produced_messages, message_info):
    user_context: UserContextVar = ContextVar("user")
    publisher.user_context = user_context

    insert_and_pool_message(publisher, uow, repo, message_info)
    assert len(produced_messages) == 1
    assert user_context.get() is None

    message_info.headers[TRANSACTIONAL_OUTBOX_AUTH_HEADER] = None
    insert_and_pool_message(publisher, uow, repo, message_info)
    assert len(produced_messages) == 2
    assert user_context.get() is None

    message_info.headers[TRANSACTIONAL_OUTBOX_AUTH_HEADER] = "me"
    insert_and_pool_message(publisher, uow, repo, message_info)
    assert len(produced_messages) == 3
    assert user_context.get() == "me"


def insert_and_pool_message(publisher, uow, repo, message) -> None:
    with uow:
        repo.insert(message)
        uow.commit()

    t = Timer(SLEEP_TIME, publisher.disable)
    t.start()

    publisher.run_polling()

    t.cancel()
