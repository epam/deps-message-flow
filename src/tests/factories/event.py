from dataclasses import dataclass
from typing import Optional

import factory

from deps_message_flow.events.common import DomainEvent


@dataclass
class SimpleEvent(DomainEvent):
    aggregate_id: str


@dataclass
class OptionalFieldEvent(DomainEvent):
    aggregate_id: str
    optional_field: Optional[str] = None


class EventFactory(factory.Factory):
    aggregate_id = factory.Faker("uuid4")

    class Meta:
        model = SimpleEvent


class OptionalFieldEventFactory(factory.Factory):
    aggregate_id = factory.Faker("uuid4")

    class Meta:
        model = OptionalFieldEvent
