import json
from typing import Any, Dict


def serialize_message(message: Dict[str, Any]) -> str:
    return json.dumps(message)


def deserialize_message(message: bytes) -> Dict[str, Any]:
    return json.loads(message)
