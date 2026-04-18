from enum import Enum


class MessagingDriverEnum(Enum):
    ASB = "asb"
    KAFKA = "kafka"
    RABBITMQ = "rabbitmq"
    GCP = "gcp"
