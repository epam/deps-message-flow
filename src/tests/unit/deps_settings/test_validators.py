from typing import Any, Optional, Type, Union

import pytest

from deps_message_flow.common.deps_settings.base_settings import BaseSettings
from deps_message_flow.common.deps_settings.exceptions import ValidationError
from deps_message_flow.common.deps_settings.validators import SettingsFieldValidator

from .conftest import TestEnum, TestStrEnum

NoneType = type(None)


@pytest.mark.parametrize(
    "value,expected",
    [
        (None, None),
        ("AnyNotNone", ValidationError),
    ],
)
def test_validate_none(value: Any, expected: Union[ValidationError, Any], base_settings_type: Type[BaseSettings]):
    field_type = NoneType
    validator = SettingsFieldValidator(base_settings_type=base_settings_type)

    if ValidationError is expected:
        with pytest.raises(ValidationError):
            validator.validate_field(value=value, field_type=field_type)
    else:
        assert expected == validator.validate_field(value=value, field_type=field_type)


@pytest.mark.parametrize(
    "value,expected",
    [
        ("str", "str"),
        (1, "1"),
        (1.1, "1.1"),
        (1.0, "1.0"),
        (TestStrEnum.VALUE, TestStrEnum.VALUE.value),
        (None, ValidationError),
    ],
)
def test_validate_str(value: Any, expected: Union[ValidationError, Any], base_settings_type: Type[BaseSettings]):
    field_type = str
    validator = SettingsFieldValidator(base_settings_type=base_settings_type)

    if ValidationError is expected:
        with pytest.raises(ValidationError):
            validator.validate_field(value=value, field_type=field_type)
    else:
        assert expected == validator.validate_field(value=value, field_type=field_type)


@pytest.mark.parametrize(
    "value,expected",
    [
        (True, True),
        (False, False),
        ("1", True),
        ("0", False),
        ("true", True),
        ("FALSE", False),
        ("str", ValidationError),
        (None, ValidationError),
        ([], ValidationError),
    ],
)
def test_validate_bool(value: Any, expected: Union[ValidationError, Any], base_settings_type: Type[BaseSettings]):
    field_type = bool
    validator = SettingsFieldValidator(base_settings_type=base_settings_type)

    if ValidationError is expected:
        with pytest.raises(ValidationError):
            validator.validate_field(value=value, field_type=field_type)
    else:
        assert expected == validator.validate_field(value=value, field_type=field_type)


@pytest.mark.parametrize(
    "value,expected",
    [
        (1, 1),
        (1.1, 1),
        ("1", 1),
        (True, 1),
        ("1.1", ValidationError),
        (1e999, ValidationError),
        ("", ValidationError),
        (None, ValidationError),
    ],
)
def test_validate_int(value: Any, expected: Union[ValidationError, Any], base_settings_type: Type[BaseSettings]):
    field_type = int
    validator = SettingsFieldValidator(base_settings_type=base_settings_type)

    if ValidationError is expected:
        with pytest.raises(ValidationError):
            validator.validate_field(value=value, field_type=field_type)
    else:
        assert expected == validator.validate_field(value=value, field_type=field_type)


@pytest.mark.parametrize(
    "value,expected",
    [
        (1.1, 1.1),
        (1, 1.0),
        ("1", 1.0),
        ("1.1", 1.1),
        (True, 1.0),
        ("", ValidationError),
        (None, ValidationError),
    ],
)
def test_validate_float(value: Any, expected: Union[ValidationError, Any], base_settings_type: Type[BaseSettings]):
    field_type = float
    validator = SettingsFieldValidator(base_settings_type=base_settings_type)

    if ValidationError is expected:
        with pytest.raises(ValidationError):
            validator.validate_field(value=value, field_type=field_type)
    else:
        assert isinstance(expected, float)
        assert expected == validator.validate_field(value=value, field_type=field_type)


@pytest.mark.parametrize(
    "value,expected,use_enum_values",
    [
        (TestEnum.VALUE.value, TestEnum.VALUE, False),
        (TestEnum.VALUE.value, TestEnum.VALUE.value, True),
        (TestEnum.VALUE, TestEnum.VALUE.value, True),
        (None, ValidationError, False),
    ],
)
def test_validate_enum(
    value, expected: Union[ValidationError, Any], use_enum_values: bool, base_settings_type: Type[BaseSettings]
):
    field_type = TestEnum
    validator = SettingsFieldValidator(base_settings_type=base_settings_type, use_enum_values=use_enum_values)
    if ValidationError is expected:
        with pytest.raises(ValidationError):
            validator.validate_field(value=value, field_type=field_type)
    else:
        assert expected == validator.validate_field(value=value, field_type=field_type)


def test_settings(empty_settings_type: Type, base_settings_type: Type[BaseSettings]):
    validator = SettingsFieldValidator(base_settings_type=base_settings_type)
    base_settings = base_settings_type()
    settings = empty_settings_type()

    assert base_settings == validator.validate_field(value=base_settings, field_type=base_settings_type)
    assert settings == validator.validate_field(value=settings, field_type=empty_settings_type)

    with pytest.raises(ValidationError):
        validator.validate_field(value="settings", field_type=base_settings_type)


@pytest.mark.parametrize(
    "value,field_type,expected",
    [
        (None, Optional[int], None),
        (1, Optional[int], 1),
        ("str", Optional[int], ValidationError),
        (1, Union[int, str], 1),
        ("1", Union[int, str], 1),
        ("1", Union[str, int], "1"),  # The order matters, we return the first successfully validated value
        (None, Union[str, int], ValidationError),
        # Nested Unions
        (True, Optional[Union[bool, Union[int, str]]], True),
        (1, Optional[Union[Union[bool], Union[int, str]]], 1),
        ("str", Optional[Union[bool, Union[int, str]]], "str"),
        (None, Optional[Union[bool, Union[int, str]]], None),
        (TestEnum.VALUE, Optional[Union[bool, Union[int, str]]], ValidationError),
    ],
)
def test_union(value, field_type, expected):
    validator = SettingsFieldValidator(base_settings_type=BaseSettings)

    if ValidationError is expected:
        with pytest.raises(ValidationError):
            validator.validate_field(value=value, field_type=field_type)
    else:
        assert expected == validator.validate_field(value=value, field_type=field_type)


@pytest.mark.parametrize(
    "value,field_type",
    [
        ([], list),
        ({}, dict),
        ("str", "str"),
    ],
)
def test_unsupported_type(value, field_type):
    validator = SettingsFieldValidator(base_settings_type=BaseSettings)

    with pytest.raises(TypeError):
        validator.validate_field(value=value, field_type=field_type)
