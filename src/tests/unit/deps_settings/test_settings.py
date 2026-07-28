import json
from dataclasses import dataclass, field, make_dataclass
from typing import Type

import pytest
from _pytest.monkeypatch import MonkeyPatch

from deps_message_flow.common.deps_settings.base_settings import BaseSettings
from deps_message_flow.common.deps_settings.exceptions import (
    RequiredFieldsMissing,
    SerializationError,
    ValidationErrors,
)

from .conftest import NonJSONSerializableEnum, TestEnum, TestStrEnum


def test_settings__basic_functionality(base_settings_type: Type[BaseSettings]):
    test_str_init_value = "hello"
    test_int_init_value = 42
    test_float_default_value = 3.33
    test_float_init_value = 5.55
    test_bool_default_value = False
    test_enum_default_value = TestEnum.VALUE

    def test_str_enum_default_factory():
        return TestStrEnum.VALUE

    @dataclass(init=False)
    class Settings(base_settings_type):
        test_str: str
        test_int: int = field()
        test_float: float = test_float_default_value
        test_bool: bool = test_bool_default_value
        test_enum: TestEnum = field(default=test_enum_default_value)
        test_str_enum: TestStrEnum = field(default_factory=test_str_enum_default_factory)

    settings = Settings(
        test_str=test_str_init_value,
        test_int=test_int_init_value,
        test_float=test_float_init_value,
        extra_init_param=123,
    )

    assert hasattr(settings, "_BaseSettings__config")
    assert settings.test_str == test_str_init_value
    assert settings.test_int == test_int_init_value
    assert settings.test_float == test_float_init_value  # Init value has the highest priority
    assert settings.test_bool is test_bool_default_value
    assert settings.test_enum == test_enum_default_value
    assert settings.test_str_enum == test_str_enum_default_factory()
    assert not hasattr(settings, "extra_init_param")


def test_settings__required_fields_missing(base_settings_type: Type[BaseSettings]):
    @dataclass(init=False)
    class Settings(base_settings_type):
        test_str: str

    with pytest.raises(RequiredFieldsMissing):
        Settings()


def test_settings__validation_errors(base_settings_type: Type[BaseSettings]):
    @dataclass(init=False)
    class Settings(base_settings_type):
        test_str: str

    with pytest.raises(ValidationErrors):
        Settings(test_str=None)

    with pytest.raises(ValidationErrors):
        Settings(test_str=None, test_int="str")


def test_settings__unsupported_type(base_settings_type: Type[BaseSettings]):
    @dataclass(init=False)
    class Settings(base_settings_type):
        test_str: dict

    with pytest.raises(TypeError):
        Settings(test_str={})


def test_settings__env_override(base_settings_type: Type[BaseSettings], monkeypatch: MonkeyPatch):
    test_str1_env_value = "test1"
    test_str2_env_value = "test2"
    test_str2_init_value = "init_value"
    test_str3_env_value = "test3"
    test_str4_env_value = "test4"
    test_str4_default_value = "default_value"

    monkeypatch.setenv("TEST_STR1", test_str1_env_value)
    monkeypatch.setenv("TEST_STR2", test_str2_env_value)
    monkeypatch.setenv("STR3", test_str3_env_value)
    monkeypatch.setenv("test_str4", test_str4_env_value)

    @dataclass(init=False)
    class Settings(base_settings_type):
        test_str1: str
        test_str2: str
        test_str3: str = field(metadata={"env": "STR3"})
        test_str4: str = test_str4_default_value

    settings = Settings(test_str2=test_str2_init_value)

    assert settings.test_str1 == test_str1_env_value
    assert settings.test_str2 == test_str2_init_value
    assert settings.test_str3 == test_str3_env_value
    assert settings.test_str4 == test_str4_env_value


def test_settings__config_env_prefix(base_settings_type: Type[BaseSettings], monkeypatch: MonkeyPatch):
    test_str1_env_value = "test1"
    test_str2_env_value = "test2"

    monkeypatch.setenv("TEST_STR1", test_str1_env_value)
    monkeypatch.setenv("STR2", test_str2_env_value)
    monkeypatch.setenv("STR3", "")

    @dataclass(init=False)
    class Settings(base_settings_type):
        str1: str
        str2: str = field(metadata={"env": "str2"})
        str3: str

        class Config:
            env_prefix: str = "TEST_"

    settings = Settings(str3="")

    assert settings.str1 == test_str1_env_value
    assert settings.str2 == test_str2_env_value

    with pytest.raises(RequiredFieldsMissing):
        Settings()


def test_settings__config_case_sensitive(base_settings_type: Type[BaseSettings], monkeypatch: MonkeyPatch):
    test_str1_env_value = "test1"
    test_str2_env_value = "test2"

    monkeypatch.setenv("TEST_STR1", test_str1_env_value)
    monkeypatch.setenv("TEST_STR2", test_str2_env_value)
    monkeypatch.setenv("TEST_STR3", "")

    @dataclass(init=False)
    class Settings(base_settings_type):
        TEST_STR1: str
        test_str2: str = field(metadata={"env": "TEST_STR2"})
        test_str3: str

        class Config:
            case_sensitive: bool = True

    settings = Settings(test_str3="")

    assert settings.TEST_STR1 == test_str1_env_value
    assert settings.test_str2 == test_str2_env_value

    with pytest.raises(RequiredFieldsMissing):
        Settings()


def test_settings__config_env_prefix_and_case_sensitive(
    base_settings_type: Type[BaseSettings], monkeypatch: MonkeyPatch
):
    test_str1_env_value = "test1"

    monkeypatch.setenv("TEST_STR1", test_str1_env_value)
    monkeypatch.setenv("TEST_STR2", test_str1_env_value)
    monkeypatch.setenv("STR3", test_str1_env_value)

    @dataclass(init=False)
    class Settings(base_settings_type):
        STR1: str
        test_str2: str
        STR3: str

        class Config:
            env_prefix: str = "TEST_"
            case_sensitive: bool = True

    settings = Settings(test_str2="", STR3="")

    assert settings.STR1 == test_str1_env_value

    with pytest.raises(RequiredFieldsMissing):
        Settings(STR3="")

    with pytest.raises(RequiredFieldsMissing):
        Settings(test_str2="")


def test_settings__config_use_enum_values(base_settings_type: Type[BaseSettings], monkeypatch: MonkeyPatch):
    test_enum_env_value = TestEnum.VALUE.value

    monkeypatch.setenv("TEST_ENUM", test_enum_env_value)

    @dataclass(init=False)
    class Settings(base_settings_type):
        test_enum: TestEnum

        class Config:
            use_enum_values: bool = True

    settings = Settings()

    assert settings.test_enum == test_enum_env_value


def test_settings__nested_settings(base_settings_type: Type[BaseSettings]):
    nested_str_default_value = "nested_str"
    top_level_str_default_value = "top_level_str"

    @dataclass(init=False)
    class NestedSettings(base_settings_type):
        nested_str: str = nested_str_default_value

    @dataclass(init=False)
    class TopLevelSettings(base_settings_type):
        nested_settings: NestedSettings
        top_level_str: str = top_level_str_default_value

    settings = TopLevelSettings(nested_settings=NestedSettings())

    assert settings.top_level_str == top_level_str_default_value
    assert settings.nested_settings.nested_str == nested_str_default_value


def test_settings__inheritance(base_settings_type: Type[BaseSettings]):
    parent_str_default_value = "parent_str"
    parent_int_default_value = 1
    child_int_override_parent_int_value = 2
    child_str_default_value = "child_str"

    @dataclass(init=False)
    class ParentSettings(base_settings_type):
        parent_str: str = parent_str_default_value
        parent_int: int = parent_int_default_value

        class Config:
            env_prefix: str = "test_"
            case_sensitive: bool = True

    @dataclass(init=False)
    class ChildSettings(ParentSettings):
        child_str: str = child_str_default_value
        parent_int: int = child_int_override_parent_int_value

        class Config:
            use_enum_values: bool = True
            case_sensitive: bool = False

    settings = ChildSettings()

    assert settings._BaseSettings__config.use_enum_values is True
    assert settings._BaseSettings__config.case_sensitive is False
    assert settings._BaseSettings__config.env_prefix == "test_"

    assert settings.child_str == child_str_default_value
    assert settings.parent_str == parent_str_default_value
    assert settings.parent_int == child_int_override_parent_int_value


def test_settings__dict_behaviour(base_settings_type: Type[BaseSettings]):
    test_str_key = "test_str"
    test_str_default_value = "test_str_value"
    test_int_key = "test_int"
    test_int_default_value = 1

    # Functions the same as
    # @dataclass(init=False)
    # class Settings(base_settings_type):
    #     test_str: str = test_str_default_value
    #     test_int: int = test_int_default_value
    settings_type = make_dataclass(
        cls_name="Settings",
        fields=[
            (test_str_key, str, test_str_default_value),
            (test_int_key, int, test_int_default_value),
        ],
        bases=(base_settings_type,),
        init=False,
    )
    settings = settings_type()

    assert settings["test_str"] == settings.test_str == test_str_default_value
    assert settings["test_int"] == settings.test_int == test_int_default_value

    equivalent_dict = {
        test_str_key: test_str_default_value,
        test_int_key: test_int_default_value,
    }

    assert dict(settings) == equivalent_dict
    assert list(iter(settings)) == list(iter(equivalent_dict))
    assert list(settings.items()) == list(equivalent_dict.items())
    assert list(settings.keys()) == list(equivalent_dict.keys())
    assert list(settings.values()) == list(equivalent_dict.values())

    @dataclass(init=False)
    class EmptySettings(BaseSettings):
        ...

    assert bool(EmptySettings()) is True


def test_settings__dict_representation(base_settings_type: Type[BaseSettings]):
    test_str_default_value = "test_str_value"
    test_int_default_value = 1
    test_non_json_serializable_enum_default_value = NonJSONSerializableEnum.VALUE

    @dataclass(init=False)
    class Settings(base_settings_type):
        test_str: str = test_str_default_value
        test_int: int = test_int_default_value
        test_enum: NonJSONSerializableEnum = test_non_json_serializable_enum_default_value

    settings = Settings()

    expected_dict_representation = {
        "test_str": test_str_default_value,
        "test_int": test_int_default_value,
        "test_enum": test_non_json_serializable_enum_default_value,
    }

    assert settings.dict() == expected_dict_representation
    assert settings.model_dump(mode="python") == expected_dict_representation


def test_settings__json_serialization(base_settings_type: Type[BaseSettings]):
    nested_enum_default_value = TestEnum.VALUE
    top_level_str_enum_default_value = TestStrEnum.VALUE
    top_level_str_default_value = "parent_str"

    @dataclass(init=False)
    class NestedSettings(base_settings_type):
        nested_enum: TestEnum = nested_enum_default_value

    @dataclass(init=False)
    class TopLevelSettings(base_settings_type):
        nested_settings: NestedSettings = field(default_factory=NestedSettings)
        top_level_str: str = top_level_str_default_value
        top_level_str_enum: TestStrEnum = top_level_str_enum_default_value

    settings = TopLevelSettings()

    expected_dict_representation = {
        "top_level_str": top_level_str_default_value,
        "top_level_str_enum": top_level_str_enum_default_value.value,
        "nested_settings": {"nested_enum": nested_enum_default_value.value},
    }

    assert settings.model_dump(mode="json") == expected_dict_representation
    json.dumps(settings.model_dump(mode="json"))


def test_settings__json_serialization__non_serializable_value(base_settings_type: Type[BaseSettings]):
    test_non_json_serializable_enum_default_value = NonJSONSerializableEnum.VALUE

    @dataclass(init=False)
    class Settings(base_settings_type):
        test_enum: NonJSONSerializableEnum = test_non_json_serializable_enum_default_value

    settings = Settings()

    with pytest.raises(SerializationError):
        settings.model_dump(mode="json")
