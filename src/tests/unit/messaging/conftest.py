import pytest

from deps_message_flow.messaging.producer import MessageUoW, MessageUoWProducer
from tests.fakes import FakeMessageListProducer


@pytest.fixture
def produced_messages():
    yield []


@pytest.fixture
def fake_producer(produced_messages):
    yield FakeMessageListProducer(produced_messages)


@pytest.fixture
def uow(fake_producer):
    yield MessageUoW(fake_producer)


@pytest.fixture
def message_uow_producer(uow):
    yield MessageUoWProducer(uow)
