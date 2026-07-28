from dataclasses import dataclass
from enum import Enum
from typing import Type

import pytest

from deps_message_flow.common.deps_settings.base_settings import BaseSettings


class TestEnum(Enum):
    VALUE: str = "value"


class TestStrEnum(str, Enum):
    VALUE: str = "value"


class NonJSONSerializableEnum(Enum):
    VALUE: Type = type


@pytest.fixture()
def base_settings_type() -> Type[BaseSettings]:
    return BaseSettings


@pytest.fixture()
def empty_settings_type(base_settings_type: Type[BaseSettings]) -> Type[BaseSettings]:
    @dataclass(init=False)
    class EmptySettings(base_settings_type):
        ...

    return EmptySettings
