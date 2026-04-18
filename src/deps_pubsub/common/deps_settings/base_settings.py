import json
from dataclasses import MISSING, Field, asdict, dataclass, fields
from enum import Enum
from os import environ
from typing import (
    Any,
    ClassVar,
    Dict,
    Iterator,
    List,
    Literal,
    NamedTuple,
    Optional,
    Tuple,
    Type,
    Union,
)

from _collections_abc import dict_items, dict_keys, dict_values

from .exceptions import (
    RequiredFieldMissing,
    RequiredFieldsMissing,
    SerializationError,
    ValidationError,
    ValidationErrorInfo,
    ValidationErrors,
)
from .validators import SettingsFieldValidator

__all__ = ["BaseSettings"]

FieldValue: Type[Tuple[Field, Any]] = NamedTuple("FieldValue", [("field", Field), ("field_value", Any)])


class DefaultConfig:
    env_prefix: str = ""
    case_sensitive: bool = False
    use_enum_values: bool = False


@dataclass(init=False)
class BaseSettings(dict):
    """
    Base class for settings, allowing values to be overridden by environment variables.
    Subclasses must be decorated with @dataclass(init=False).
    Is a subclass of dict for compatibility with some pydantic versions,
    dict behaviour should not be used for other reasons

    The nested Config class can be used to customize the behavior of the settings:
    - env_prefix: Prefix for environment variables;
    - case_sensitive: Whether environment variable names are case-sensitive;
    - use_enum_values: Whether to populate models with the value property of enums, rather than the raw enum.
    DefaultConfig class is used as default config.

    Fields without type annotations will be ignored.
    All field values are validated using SettingsFieldValidator.
    Can use dataclasses.field to set default, default_factory and metadata.
    If field metadata includes "env" key with string value it will be used when discovering field value from env

    If extra validation is needed it may be included in subclass's __init__.

    Usage:
        @dataclass(init=False)
        class ExampleSettings(BaseSettings):
            setting1: str
            setting2: bool = field(metadata={"env": "SETTING33"})
            setting3: Optional[Union[int, str]] = None
            setting4: float = field(default_factory=random.random, metadata={"extra_data": 123})

            class Config:
                use_enum_values = False
                env_prefix = "example_"

            def __init__(self, **kwargs) -> None:
                super().__init__(**kwargs)
                self.custom_validation_function()
    """

    __config: ClassVar[Type[DefaultConfig]]

    def __new__(cls: Type["BaseSettings"], *args, **kwargs) -> "BaseSettings":
        """
        Populates __config attribute
        """

        class Config(DefaultConfig):
            ...

        base_config: Type[DefaultConfig] = Config

        # Settings configuration values are stored in nested `Config` classes
        # We walk the inheritance chain and override base_config values with values of subclasses' Config classes
        for base in reversed(cls.__mro__[:-1]):
            if issubclass(cls, BaseSettings):
                base_config = cls._combine_config(
                    override_config=getattr(base, "Config", None), base_config=base_config
                )

        cls.__config = base_config

        return super().__new__(cls)

    def __init__(self, **kwargs: Any) -> None:
        field_values: List[FieldValue] = self._get_field_values(field_overrides=kwargs)
        field_values = self._validate_field_values(field_values=field_values)

        for field_, field_value in field_values:
            setattr(self, field_.name, field_value)

    def __getitem__(self, key: str) -> Any:
        return self.__dict__[key]

    def __iter__(self) -> Iterator:
        return iter(self.__dict__)

    def __bool__(self) -> bool:
        return True

    def items(self) -> dict_items:
        return self.__dict__.items()

    def keys(self) -> dict_keys:
        return self.__dict__.keys()

    def values(self) -> dict_values:
        return self.__dict__.values()

    def dict(self) -> Dict[str, Any]:
        """
        Generate a dictionary representation of the model
        Applies recursively, may contain non-JSON-serializable Python objects.
        """
        return asdict(self)

    def model_dump(self, *, mode: Union[Literal["json", "python"], str] = "python") -> Dict[str, Any]:
        """
        Generate a dictionary representation of the model
        If mode is 'python', the output may contain non-JSON-serializable Python objects.
        If mode is 'json', the output will only contain JSON serializable types
        """
        if mode == "python":
            return asdict(self)
        else:
            return asdict(self, dict_factory=self._json_serializable_dict_factory)

    def _get_field_values(self, field_overrides: Dict[str, Any]) -> List[FieldValue]:
        discovered_fields: List[FieldValue] = []
        missing_fields: List[str] = []

        env_vars: Dict[str, str] = (
            dict(environ) if self.__config.case_sensitive else {name.lower(): value for name, value in environ.items()}
        )

        for field_ in fields(self):
            try:
                field_value = self._discover_value_from_env(
                    field_=field_, env_vars=env_vars, field_overrides=field_overrides
                )
                discovered_fields.append(FieldValue(field=field_, field_value=field_value))
            except RequiredFieldMissing:
                missing_fields.append(field_.name)

        if missing_fields:
            raise RequiredFieldsMissing(missing_fields)

        return discovered_fields

    def _discover_value_from_env(self, field_: Field, env_vars: Dict[str, str], field_overrides: Dict[str, Any]) -> Any:
        if field_.name in field_overrides:
            return field_overrides[field_.name]

        if not (isinstance(field_.type, type) and issubclass(field_.type, BaseSettings)):
            if (metadata_env_name := field_.metadata.get("env", None)) and isinstance(metadata_env_name, str):
                env_variable_name = metadata_env_name
            else:
                env_variable_name = self.__config.env_prefix + field_.name

            if not self.__config.case_sensitive:
                env_variable_name = env_variable_name.lower()

            if env_variable_name in env_vars:
                return env_vars.get(env_variable_name)

        if field_.default is MISSING and field_.default_factory is MISSING:
            raise RequiredFieldMissing

        return field_.default_factory() if field_.default_factory is not MISSING else field_.default

    def _validate_field_values(self, field_values: List[FieldValue]) -> List[FieldValue]:
        validated_values: List[FieldValue] = []
        validation_errors: List[ValidationErrorInfo] = []
        validator = SettingsFieldValidator(
            base_settings_type=BaseSettings, use_enum_values=self.__config.use_enum_values
        )

        for field_, field_value in field_values:
            try:
                field_value = validator.validate_field(value=field_value, field_type=field_.type)  # type: ignore
                validated_values.append(FieldValue(field_, field_value))
            except ValidationError:
                validation_errors.append(ValidationErrorInfo(name=field_.name, value=field_value))

        if validation_errors:
            raise ValidationErrors(validation_errors)

        return validated_values

    @classmethod
    def _json_serializable_dict_factory(cls, data: List[Tuple[str, Any]]) -> Dict[str, Any]:
        result_dict = {}

        for key, value in data:
            if isinstance(value, Enum):
                value = value.value
            if isinstance(value, BaseSettings):
                value = value.model_dump(mode="json")

            if not cls._is_json_serializable(value):
                raise SerializationError(type(value))
            result_dict[key] = value

        return result_dict

    @staticmethod
    def _combine_config(
        override_config: Optional[Type[DefaultConfig]], base_config: Type[DefaultConfig]
    ) -> Type[DefaultConfig]:
        # Sets all non-private attrs from override_config into base_config
        if override_config is not None:
            for attribute in dir(override_config):
                if not attribute.startswith("__"):
                    setattr(base_config, attribute, getattr(override_config, attribute))

        return base_config

    @staticmethod
    def _is_json_serializable(value: Any) -> bool:
        try:
            json.dumps(value)
            return True
        except (TypeError, OverflowError):
            return False
