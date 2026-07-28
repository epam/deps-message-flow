import io
import json
from dataclasses import fields
from struct import unpack
from typing import Any, Dict, Optional, Type

from fastavro import parse_schema, schemaless_reader

from deps_message_flow.events.exceptions import DeserializationError, MessageTooSmall
from deps_message_flow.events.mappers.avro.constants import (
    CONFLUENT_HEADER_LENGTH,
    MAGIC_BYTE,
    deserialization_error,
    message_too_small,
)
from deps_message_flow.events.mappers.avro.interfaces import ISchemaRegistryClient
from deps_message_flow.events.mappers.interfaces import IDeserializer, T


class AvroDeserializer(IDeserializer):
    def __init__(
        self,
        schema_registry_client: ISchemaRegistryClient,
        *,
        obj_to_reader_schema_mapping: Optional[Dict[str, Any]] = None
    ) -> None:
        self._schema_registry_client = schema_registry_client
        self._obj_to_reader_schema_mapping = obj_to_reader_schema_mapping if obj_to_reader_schema_mapping else {}

        self._writer_schemas: Dict[int, Dict] = {}

    def deserialize(self, obj_class: Type[T], payload: bytes) -> T:
        if len(payload) <= CONFLUENT_HEADER_LENGTH:
            raise MessageTooSmall(message_too_small)

        with io.BytesIO(payload) as fo:
            magic, schema_id = unpack(">bI", fo.read(CONFLUENT_HEADER_LENGTH))

            if magic != MAGIC_BYTE:
                raise DeserializationError(deserialization_error)

            writer_schema = self._writer_schemas.get(schema_id, None)

            if writer_schema is None:
                schema = self._schema_registry_client.get_schema(schema_id)
                writer_schema = parse_schema(json.loads(schema.schema_str))
                self._writer_schemas[schema_id] = writer_schema

            reader_schema = self._obj_to_reader_schema_mapping.get(obj_class.__name__)

            obj_dict = schemaless_reader(fo, writer_schema, reader_schema)

            obj_class_field_names = {f.name for f in fields(obj_class)}
            filtered_dict = {key: value for key, value in obj_dict.items() if key in obj_class_field_names}

            return obj_class(**filtered_dict)  # type: ignore
