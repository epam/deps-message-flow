from typing import Any, Dict, Optional

__all__ = ["SagaData"]


class SagaData:
    def __init__(self, entity_id: Optional[str] = None):
        self._entity_id = entity_id

    @property
    def entity_id(self) -> Optional[str]:
        return self._entity_id

    @entity_id.setter
    def entity_id(self, value: Optional[str]) -> None:
        self._entity_id = value

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entity_id": self.entity_id,
        }

    @classmethod
    def from_dict(cls, raw_data: Dict[str, Any]) -> "SagaData":
        return cls(
            entity_id=raw_data["entity_id"],
        )
