import json
from dataclasses import asdict, fields
from typing import Type

from deps_message_flow.events.exceptions import RequiredFieldsMissing
from deps_message_flow.events.mappers.interfaces import IDeserializer, ISerializer, T


class JsonMapper(ISerializer, IDeserializer):
    def serialize(self, obj: T) -> bytes:
        return json.dumps(asdict(obj)).encode()

    def deserialize(self, obj_class: Type[T], payload: bytes) -> T:
        obj_class_field_names = [f.name for f in fields(obj_class)]
        try:
            return obj_class(
                **{key: value for key, value in json.loads(payload).items() if key in obj_class_field_names}
            )  # type: ignore
        except TypeError as error:
            raise RequiredFieldsMissing(f"{obj_class.__name__}.{error.args[0]}") from None
