from enum import Enum


class CompositeHeaders(str, Enum):
    ROUTING_INFO = "routing_info"
    USER = "user"
