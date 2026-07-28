MAGIC_BYTE = 0
CONFLUENT_HEADER_LENGTH = 5

schema_not_found = "Schema for event {event} not founded"
wrong_event_type = "Events should be dataclasses"
message_too_small = "Message too small. This message was not produced with a Confluent Avro serializer"
deserialization_error = "Unknown magic byte. This message was not produced with a Confluent Schema Registry serializer"
