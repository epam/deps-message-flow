from contextvars import ContextVar

import pytest
from transactional_messaging import MessageRepository, UserContextVar
from transactional_messaging.constants import TRANSACTIONAL_OUTBOX_AUTH_HEADER
from transactional_outbox import TOProducer

from deps_message_flow.messaging.common import Message


@pytest.fixture
def repo(message_repo):
    return message_repo


@pytest.fixture
def producer(message_repo, uow):
    return TOProducer(
        message_repo=message_repo,
        uow=uow,
    )


@pytest.fixture
def destination():
    return "faraway"


@pytest.fixture
def message():
    return Message(
        payload=b"[someting]",
        headers={"Autorisation": "token"},
    )


@pytest.mark.to
def test_send_message_basic__message_saved(uow, repo, producer, destination, message):
    with uow:
        messages = list(repo.get_all())
        assert len(messages) == 0

        producer.send(destination, message)

    with uow:
        messages = list(repo.get_all())
        assert len(messages) == 0

        producer.send(destination, message)

        uow.commit()

    with uow:
        messages = list(repo.get_all())
        assert len(messages) == 1

        message_info = messages[0]
        assert message_info.destination == destination
        assert message_info.payload == message.payload
        assert message_info.headers == message.headers

        assert TRANSACTIONAL_OUTBOX_AUTH_HEADER not in message_info.headers


@pytest.mark.to
def test_send_message_with_auth_empty_user__none_added(uow, repo, producer, destination, message):
    user_context: UserContextVar = ContextVar("user")
    producer.user_context = user_context

    with uow:
        producer.send(destination, message)

        uow.commit()

    with uow:
        messages = list(repo.get_all())
        assert len(messages) == 1

        message_info = messages[0]
        assert message_info.headers[TRANSACTIONAL_OUTBOX_AUTH_HEADER] is None


@pytest.mark.to
def test_send_message_with_auth_user__auth_header_added(uow, repo, producer, destination, message):
    user_context: UserContextVar = ContextVar("user")
    producer.user_context = user_context

    user = "me"
    user_context.set(user)

    with uow:
        producer.send(destination, message)

        uow.commit()

    with uow:
        messages = list(repo.get_all())
        assert len(messages) == 1

        message_info = messages[0]
        assert message_info.headers[TRANSACTIONAL_OUTBOX_AUTH_HEADER] == user
