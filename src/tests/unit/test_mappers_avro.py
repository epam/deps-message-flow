import pytest

from deps_message_flow.events.common import DomainEvent
from deps_message_flow.events.exceptions import SchemaNotFound
from deps_message_flow.events.exceptions.common import DeserializationError
from deps_message_flow.events.exceptions.mappers import MessageTooSmall
from deps_message_flow.events.mappers.avro import AvroDeserializer, AvroSerializer
from tests.factories.event import SimpleEvent


def test__avro_serializer(avro_serializer: AvroSerializer):
    test_event = SimpleEvent(aggregate_id="JH83e9ed57-b1cd-423d-b042-e12e331f17a9")
    expected_output = b"\x00\x00\x00\x04\xd2LJH83e9ed57-b1cd-423d-b042-e12e331f17a9"

    assert expected_output == avro_serializer.serialize(test_event)


def test__avro_serializer__schema_not_found(avro_serializer: AvroSerializer):
    test_event = DomainEvent()

    with pytest.raises(SchemaNotFound) as excinfo:
        avro_serializer.serialize(test_event)

    assert "not found" in str(excinfo.value)


def test__avro_deserializer(avro_deserializer: AvroDeserializer):
    test_payload = b"\x00\x00\x00\x04\xd2LJH83e9ed57-b1cd-423d-b042-e12e331f17a9"

    expected_output = SimpleEvent(aggregate_id="JH83e9ed57-b1cd-423d-b042-e12e331f17a9")

    assert expected_output == avro_deserializer.deserialize(SimpleEvent, test_payload)


def test__avro_deserializer__message_too_small(avro_deserializer: AvroDeserializer):
    test_payload = b"\x00\x00\x00"

    with pytest.raises(MessageTooSmall) as excinfo:
        avro_deserializer.deserialize(SimpleEvent, test_payload)

    assert "too small" in str(excinfo.value)


def test__avro_deserializer__wrong_serialization(avro_deserializer: AvroDeserializer):
    test_payload = b"\x01\x00\x00\x04\xd2LJH83e9ed57-b1cd-423d-b042-e12e331f17a9"

    with pytest.raises(DeserializationError) as excinfo:
        avro_deserializer.deserialize(SimpleEvent, test_payload)

    assert "Unknown magic byte" in str(excinfo.value)
