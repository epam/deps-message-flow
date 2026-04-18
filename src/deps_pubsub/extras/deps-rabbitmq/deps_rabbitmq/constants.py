from enum import Enum


class ConsumerStrategies(str, Enum):
    DATA_CONSISTENCY = "DATA_CONSISTENCY"
    AVAILABILITY = "AVAILABILITY"
