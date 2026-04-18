from typing import Any, List, NamedTuple

__all__ = [
    "RequiredFieldMissing",
    "RequiredFieldsMissing",
    "ValidationErrorInfo",
    "ValidationError",
    "ValidationErrors",
    "SerializationError",
]

ValidationErrorInfo = NamedTuple("ValidationErrorInfo", [("name", str), ("value", Any)])


class RequiredFieldMissing(Exception):
    pass


class RequiredFieldsMissing(Exception):
    def __init__(self, missing_fields: List[str]) -> None:
        message = "Required fields are missing: " + ",".join(f"{name}" for name in missing_fields)
        super().__init__(message)


class ValidationError(Exception):
    pass


class ValidationErrors(Exception):
    def __init__(self, validation_errors: List[ValidationErrorInfo]) -> None:
        message = "Fields have invalid values:\n" + "\n".join(
            f"\t{name} = {value}" for name, value in validation_errors
        )
        super().__init__(message)


class SerializationError(Exception):
    def __init__(self, type_: type):
        super().__init__(f"Unable to serialize type: {type_}")
