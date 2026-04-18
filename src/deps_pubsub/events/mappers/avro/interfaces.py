from typing import Protocol


class ISchema(Protocol):
    schema_str: str
    schema_type: str


class IRegisteredSchema(Protocol):
    schema_id: int
    schema: ISchema
    subject: str
    version: int


class ISchemaRegistryClient(Protocol):
    def get_schema(self, schema_id: int) -> ISchema:
        ...

    def get_latest_version(self, subject_name: str) -> IRegisteredSchema:
        ...
