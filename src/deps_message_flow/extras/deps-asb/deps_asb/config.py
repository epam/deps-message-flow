from dataclasses import dataclass
from typing import Optional

from deps_message_flow.common.deps_settings import BaseSettings

from .subscription_strategy import ASBSubscriptionStrategy


@dataclass(init=False)
class ASBSettings(BaseSettings):
    topic_name: str = "deps-topic"
    topic_size: int = 5 * 1024000000  # 5 GB
    default_message_ttl: int = 60 * 60 * 24 * 14  # 14 days
    topic_delete_on_idle: int = 14 * 24 * 60 * 60  # 14 days
    subscription_delete_on_idle: int = 14 * 24 * 60 * 60  # 14 days
    lock_duration: int = 300  # 300 seconds
    max_delivery_count: int = 30
    dead_lettering_on_message_expiration: bool = True
    dead_queue: Optional[str] = None
    subscription_name: Optional[str] = None
    subscription_strategy: ASBSubscriptionStrategy = ASBSubscriptionStrategy.DEFAULT

    class Config:
        env_prefix: str = "asb_"
        case_sensitive: bool = False
