from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional

from sqlalchemy.engine import Connection

Json = Dict[str, Any]
MessagePk = int
ConnectionProvider = Callable[[], Connection]

UserCreds = Json
UserContextVar = ContextVar[Optional[UserCreds]]


@dataclass
class MessageInfo:
    destination: str
    payload: bytes
    headers: Json
    pk: Optional[MessagePk] = None
