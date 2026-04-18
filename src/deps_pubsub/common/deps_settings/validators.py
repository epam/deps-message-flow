from enum import Enum
from typing import Any, Set, Type, Union, get_args, get_origin

from .exceptions import ValidationError

__all__ = ["SettingsFieldValidator"]

NoneType = type(None)


class SettingsFieldValidator:
    _BOOL_FALSE: Set[str] = {"0", "false"}
    _BOOL_TRUE: Set[str] = {"1", "true"}

    def __init__(self, base_settings_type: type, use_enum_values: bool = False) -> None:
        self._base_settings_type = base_settings_type
        self._use_enum_values = use_enum_values

    def validate_field(self, value: Any, field_type: Type) -> Any:
        if field_type is NoneType:
            return self._validate_none(value)
        if field_type is str:
            return self._validate_str(value)
        if field_type is bool:
            return self._validate_bool(value)
        if field_type is int:
            return self._validate_int(value)
        if field_type is float:
            return self._validate_float(value)
        if get_origin(field_type) is Union:
            return self._validate_union(value=value, field_type=field_type)
        # Check for type instances because aliases like Union cannot be used in `issubclass`
        if isinstance(field_type, type):
            if issubclass(field_type, Enum):
                return self._validate_enum(value=value, field_type=field_type)
            if issubclass(field_type, self._base_settings_type):
                return self._validate_settings(value=value, field_type=field_type)

        raise TypeError(f"Unsupported type `{field_type}`")

    def _validate_union(self, value: Any, field_type: Type) -> Any:
        # Validate for every type in a Union, return the first valid result
        union_types = get_args(field_type)
        for union_type in union_types:
            try:
                validated_value = self.validate_field(value=value, field_type=union_type)
            except ValidationError:
                continue
            return validated_value

        raise ValidationError

    def _validate_enum(self, value: Any, field_type: Type[Enum]) -> Any:
        try:
            enum_item = field_type(value)
        except ValueError:
            raise ValidationError

        return enum_item.value if self._use_enum_values else enum_item

    @classmethod
    def _validate_bool(cls, value: Any) -> bool:
        if value is True or value is False:
            return value

        if isinstance(value, str):
            value = value.lower()
        try:
            if value in cls._BOOL_TRUE:
                return True
            if value in cls._BOOL_FALSE:
                return False
        except TypeError:
            raise ValidationError

        raise ValidationError

    @staticmethod
    def _validate_none(value: Any) -> None:
        if value is None:
            return None

        raise ValidationError

    @staticmethod
    def _validate_str(value: Any) -> str:
        if isinstance(value, str):
            return value.value if isinstance(value, Enum) else value
        if isinstance(value, (float, int)):
            return str(value)

        raise ValidationError

    @staticmethod
    def _validate_int(value: Any) -> int:
        if isinstance(value, int) and not isinstance(value, bool):
            return value

        try:
            return int(value)
        except (TypeError, ValueError, OverflowError):
            raise ValidationError

    @staticmethod
    def _validate_float(value: Any) -> float:
        if isinstance(value, float):
            return value

        try:
            return float(value)
        except (TypeError, ValueError):
            raise ValidationError

    @staticmethod
    def _validate_settings(value: Any, field_type: Type):
        if isinstance(value, field_type):
            return value

        raise ValidationError
