#
# Copyright © 2021 EPAM Systems, Inc. All Rights Reserved. All information contained herein is, and remains the
# property of EPAM Systems, Inc. and/or its suppliers and is protected by international intellectual
# property law. Dissemination of this information or reproduction of this material is strictly forbidden,
# unless prior written permission is obtained from EPAM Systems, Inc
#

from dataclasses import dataclass, field, fields
from enum import Enum
from typing import Any, Dict, Optional
from uuid import uuid4

from deps_pubsub.common.deps_settings import BaseSettings


class _AutoOffsetResetEnum(Enum):
    SMALLEST = "smallest"
    EARLIEST = "earliest"
    BEGINNING = "beginning"
    LARGEST = "largest"
    LATEST = "latest"
    END = "end"
    ERROR = "error"


class _SecurityLayerMechanism(Enum):
    GSSAPI = "GSSAPI"
    PLAIN = "PLAIN"
    OAUTHBEARER = "OAUTHBEARER"
    SCRAM_SHA_256 = "SCRAM-SHA-256"
    SCRAM_SHA_512 = "SCRAM-SHA-512"


class _SecurityProtocol(Enum):
    PLAINTEXT = "plaintext"
    SSL = "ssl"
    SASL_PLAINTEXT = "sasl_plaintext"
    SASL_SSL = "sasl_ssl"


# TODO: Valery Litskevich make more configurable
@dataclass(init=False)
class KafkaSettings(BaseSettings):
    group_id: str = field(metadata={"is_consumer_config": True})
    dlx_topic: Optional[str] = None
    default_topic_partition_count: int = 1
    auto_offset_reset: _AutoOffsetResetEnum = field(
        default=_AutoOffsetResetEnum.LATEST, metadata={"is_consumer_config": True}
    )
    enable_auto_commit: bool = field(default=False, metadata={"is_consumer_config": True})
    session_timeout_ms: int = field(default=45000, metadata={"is_consumer_config": True})
    max_poll_interval_ms: int = field(default=300000, metadata={"is_consumer_config": True})
    auto_commit_interval_ms: int = field(default=5000, metadata={"is_consumer_config": True})
    enable_auto_offset_store: bool = field(default=True, metadata={"is_consumer_config": True})
    group_instance_id: str = field(default=uuid4().hex, metadata={"is_consumer_config": True})
    request_required_acks: int = field(default=-1, metadata={"is_producer_config": True})
    enable_idempotence: bool = field(default=False, metadata={"is_producer_config": True})
    sasl_mechanism: Optional[_SecurityLayerMechanism] = field(
        default=None,
        metadata={
            "is_consumer_config": True,
            "is_producer_config": True,
            "is_admin_config": True,
        },
    )
    security_protocol: Optional[_SecurityProtocol] = field(
        default=None,
        metadata={
            "is_consumer_config": True,
            "is_producer_config": True,
            "is_admin_config": True,
        },
    )
    sasl_username: Optional[str] = field(
        default=None,
        metadata={
            "is_consumer_config": True,
            "is_producer_config": True,
            "is_admin_config": True,
        },
    )
    sasl_password: Optional[str] = field(
        default=None,
        metadata={
            "is_consumer_config": True,
            "is_producer_config": True,
            "is_admin_config": True,
        },
    )

    class Config:
        env_prefix: str = "kafka_"
        case_sensitive: bool = False
        use_enum_values: bool = True

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)

        self.check_auto_offset_store()
        self.validate_request_required_acks()

    def check_auto_offset_store(self) -> None:
        if not self.enable_auto_offset_store and not self.enable_auto_commit:
            raise ValueError("`Auto commit` has to be enabled when `Auto offset store` is disabled")

    def validate_request_required_acks(self) -> None:
        if not -1 <= self.request_required_acks <= 1000:
            raise ValueError("`request_required_acks` has to be in range [-1, 1000]")

    def get_consumer_config(self) -> Dict[str, Any]:
        return self._get_config("is_consumer_config")

    def get_producer_config(self) -> Dict[str, Any]:
        return self._get_config("is_producer_config")

    def get_admin_config(self) -> Dict[str, Any]:
        return self._get_config("is_admin_config")

    def _get_config(self, key: str) -> Dict[str, Any]:
        config = {}
        for field_ in fields(self):
            is_config_parameter = field_.metadata.get(key, False)
            value = getattr(self, field_.name, None)
            if is_config_parameter and value is not None:
                config[field_.name.replace("_", ".")] = value

        return config
