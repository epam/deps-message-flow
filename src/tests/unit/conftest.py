import json
from dataclasses import asdict
from queue import Queue
from uuid import uuid4

import pytest
from pytest_factoryboy import register

from deps_message_flow.commands.common import CommandMessageHeaders
from deps_message_flow.commands.common.command import Command
from deps_message_flow.commands.common.command_util import make_message_for_command
from deps_message_flow.commands.consumer import (
    CommandDispatcher,
    CommandWithDestinationBuilder,
)
from deps_message_flow.commands.consumer.command_handlers_builder import (
    CommandHandlersBuilder,
)
from deps_message_flow.events.common.domain_event import DomainEvent
from deps_message_flow.events.common.event_message_headers import EventMessageHeaders
from deps_message_flow.events.mappers.avro import AvroDeserializer, AvroSerializer
from deps_message_flow.events.publisher import DomainEventPublisher
from deps_message_flow.events.subscriber import DomainEventDispatcher
from deps_message_flow.events.subscriber.domain_event_handlers_builder import (
    DomainEventHandlersBuilder,
)
from tests.factories import (
    CommandFactory,
    CommandMessageFactory,
    EventFactory,
    MessageFactory,
    OptionalFieldEventFactory,
    SimpleEvent,
)
from tests.factories.command import SimpleCommand
from tests.fakes import FakeMessageConsumer, FakeMessageProducer
from tests.fakes.schema_registry import (
    FakeSchemaRegistryClient,
    RegisteredSchema,
    Schema,
)


@pytest.fixture
def queue():
    return Queue()


@pytest.fixture
def producer(queue):
    return FakeMessageProducer(queue)


@pytest.fixture
def consumer(queue):
    return FakeMessageConsumer(queue)


@pytest.fixture
def event_publisher(producer):
    return DomainEventPublisher(producer)


@pytest.fixture
def test_event_message():
    test_message = MessageFactory()
    test_aggregate_type = test_message.get_header(EventMessageHeaders.AGGREGATE_TYPE)
    return test_aggregate_type, test_message


@pytest.fixture
def domain_event_message():
    test_message = MessageFactory()
    test_aggregate_type = test_message.get_header(EventMessageHeaders.AGGREGATE_TYPE)
    test_message.set_header(EventMessageHeaders.EVENT_TYPE, DomainEvent.__name__)
    return test_aggregate_type, test_message


@pytest.fixture
def test_command_message():
    return CommandMessageFactory()


@pytest.fixture
def command_message():
    test_message = CommandMessageFactory()
    test_message.set_header(CommandMessageHeaders.COMMAND_TYPE, Command.__name__)
    return test_message


@pytest.fixture
def callback(queue):
    def cb(message):
        queue.put_nowait(message)

    return cb


@pytest.fixture
def command_callback(queue):
    def cb(message):

        reply = (CommandWithDestinationBuilder.send(CommandFactory()).to(uuid4().hex).build(),)
        return [
            make_message_for_command(
                uuid4().hex,
                json.dumps(asdict(CommandFactory())),
                SimpleCommand.__class__.__name__,
                "NONE",
            )
        ]

    return cb


@pytest.fixture
def event_handlers(test_event_message, callback):
    test_aggregate_type, _ = test_event_message
    builder = DomainEventHandlersBuilder.for_aggregate_type(test_aggregate_type).on_event(SimpleEvent, callback)
    return builder.build()


@pytest.fixture
def event_dispatcher(event_handlers, consumer):
    return DomainEventDispatcher(event_handlers, consumer)


@pytest.fixture
def command_handlers(test_command_message, command_callback):
    return (
        CommandHandlersBuilder.from_channel(test_command_message.get_header(CommandMessageHeaders.DESTINATION))
        .on_message(SimpleCommand, command_callback)
        .build()
    )


@pytest.fixture
def command_dispatcher(command_handlers, consumer, producer):
    return CommandDispatcher(command_handlers, consumer, producer)


@pytest.fixture
def schema_str():
    return """
        {"namespace": "test.avro",
    "type": "record",
    "name": "SimpleEvent",
    "fields": [
        {"name": "aggregate_id", "type": "string"}
    ]
    }
    """


@pytest.fixture
def test_schema(schema_str):
    return Schema(schema_str=schema_str, schema_type="AVRO")


@pytest.fixture
def registred_test_schema(test_schema):
    return RegisteredSchema(schema_id=1234, schema=test_schema, subject="SimpleEvent", version=1234)


@pytest.fixture
def schema_registry(test_schema, registred_test_schema):
    return FakeSchemaRegistryClient({1234: test_schema}, {"SimpleEvent": registred_test_schema})


@pytest.fixture
def event_mapper():
    return {SimpleEvent: 1234}


@pytest.fixture
def avro_serializer(schema_registry, event_mapper):
    return AvroSerializer(schema_registry, event_mapper)


@pytest.fixture
def avro_deserializer(schema_registry):
    return AvroDeserializer(schema_registry)


register(MessageFactory)
register(EventFactory)
register(OptionalFieldEventFactory)
register(CommandFactory)
register(CommandMessageFactory)
