import io
import json
from dataclasses import asdict, is_dataclass
from struct import pack
from typing import Dict, Type, Union

from fastavro import parse_schema, schemaless_writer

from deps_message_flow.commands.common import C
from deps_message_flow.events.common import DE
from deps_message_flow.events.exceptions import SchemaNotFound, WrongEventType
from deps_message_flow.events.mappers.avro.constants import (
    MAGIC_BYTE,
    schema_not_found,
    wrong_event_type,
)
from deps_message_flow.events.mappers.avro.interfaces import ISchemaRegistryClient
from deps_message_flow.events.mappers.interfaces import ISerializer, T


class AvroSerializer(ISerializer):
    def __init__(
        self,
        schema_registry_client: ISchemaRegistryClient,
        schema_id_mapper: Dict[Type[T], int],
    ) -> None:
        self._schema_registry_client = schema_registry_client
        self._schema_id_mapper = schema_id_mapper

    def serialize(self, obj: T) -> bytes:
        schema_id = self._schema_id_mapper.get(obj.__class__, None)  # type: ignore

        if schema_id is None:
            raise SchemaNotFound(schema_not_found.format(event=obj))

        schema = self._schema_registry_client.get_schema(schema_id)
        parsed_schema = parse_schema(json.loads(schema.schema_str))

        if not is_dataclass(obj):
            raise WrongEventType(wrong_event_type)

        with io.BytesIO() as fo:
            fo.write(pack(">bI", MAGIC_BYTE, schema_id))
            schemaless_writer(fo, parsed_schema, asdict(obj))
            return fo.getvalue()
