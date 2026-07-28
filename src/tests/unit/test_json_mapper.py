import json
import re
from uuid import uuid4

import pytest

from deps_message_flow.events.exceptions import RequiredFieldsMissing
from deps_message_flow.events.mappers import JsonMapper
from tests.factories import OptionalFieldEvent, SimpleEvent


def test__serialize_event__ok(event_factory):
    aggregate_id = uuid4().hex
    json_mapper = JsonMapper()
    event = event_factory(aggregate_id=aggregate_id)

    serialized_event = json_mapper.serialize(event)

    assert serialized_event == json.dumps({"aggregate_id": aggregate_id}).encode()


def test__deserialize_event__ok(event_factory):
    aggregate_id = uuid4().hex
    json_mapper = JsonMapper()
    event = event_factory(aggregate_id=aggregate_id)
    payload = json.dumps({"aggregate_id": aggregate_id}).encode()

    deserialized_event = json_mapper.deserialize(SimpleEvent, payload)

    assert deserialized_event == event


@pytest.mark.parametrize(
    "payload",
    [
        ({"aggregate_id": "aggregate_id", "extra_field": uuid4().hex}),
        ({"extra_field": uuid4().hex, "aggregate_id": "aggregate_id"}),
    ],
)
def test__deserialize_event_with_extra_field__ok(payload, event_factory):
    json_mapper = JsonMapper()
    event = event_factory(aggregate_id="aggregate_id")
    payload = json.dumps(payload).encode()

    deserialized_event = json_mapper.deserialize(SimpleEvent, payload)

    assert deserialized_event == event


def test__deserialize_event_missing_required_field__exception():
    json_mapper = JsonMapper()
    payload = json.dumps({}).encode()

    with pytest.raises(
        RequiredFieldsMissing,
        match=re.escape("SimpleEvent.__init__() missing 1 required positional argument: 'aggregate_id'"),
    ):
        json_mapper.deserialize(SimpleEvent, payload)


def test__deserialize_event_missing_optional_field__ok(optional_field_event_factory):
    aggregate_id = uuid4().hex
    json_mapper = JsonMapper()
    event = optional_field_event_factory(aggregate_id=aggregate_id)
    payload = json.dumps({"aggregate_id": aggregate_id}).encode()

    deserialized_event = json_mapper.deserialize(OptionalFieldEvent, payload)

    assert deserialized_event == event
