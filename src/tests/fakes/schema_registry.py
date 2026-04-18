from dataclasses import dataclass
from typing import Dict


@dataclass
class Schema:
    schema_str: str
    schema_type: str


@dataclass
class RegisteredSchema:
    schema_id: int
    schema: Schema
    subject: str
    version: int


class FakeSchemaRegistryClient:
    def __init__(
        self,
        schema_id_index: Dict[int, Schema],
        subject_name_index: Dict[str, RegisteredSchema],
    ) -> None:
        self._schema_id_index = schema_id_index
        self._subject_name_index = subject_name_index

    def get_schema(self, schema_id: int) -> Schema:
        return self._schema_id_index[schema_id] if self._schema_id_index.get(schema_id) else None

    def get_latest_version(self, subject_name: str) -> RegisteredSchema:
        return self._subject_name_index[subject_name] if self._subject_name_index.get(subject_name) else None
