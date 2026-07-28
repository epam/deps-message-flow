from enum import Enum


class ASBSubscriptionStrategy(str, Enum):
    DEFAULT = "with_preparation"
    NO_PREPARATION = "no_preparation"
