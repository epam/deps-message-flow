from dataclasses import dataclass

from deps_message_flow.common.deps_settings import BaseSettings


@dataclass(init=False)
class GCPPubSubSettings(BaseSettings):
    project_id: str
    timeout: int = 5
    enable_message_ordering: bool = False
    enable_exactly_once_delivery: bool = False

    class Config:
        env_prefix: str = "gcp_"
        case_sensitive: bool = False
