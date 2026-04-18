#
# Copyright © 2021 EPAM Systems, Inc. All Rights Reserved. All information contained herein is, and remains the
# property of EPAM Systems, Inc. and/or its suppliers and is protected by international intellectual
# property law. Dissemination of this information or reproduction of this material is strictly forbidden,
# unless prior written permission is obtained from EPAM Systems, Inc
#

import ssl
from dataclasses import dataclass
from typing import Any, Dict, Optional
from urllib.parse import urlparse

from deps_pubsub.common.deps_settings import BaseSettings

from .constants import ConsumerStrategies

__all__ = ["RabbitMQTLSSettings", "RabbitMQSettings", "NewRabbitMQSettings"]


@dataclass(init=False)
class RabbitMQTLSSettings(BaseSettings):
    host: Optional[str] = None
    port: Optional[int] = None
    user: Optional[str] = None
    password: Optional[str] = None
    vhost: Optional[str] = None
    subject: Optional[str] = None
    ca_cert: Optional[str] = None
    client_cert: Optional[str] = None
    client_key: Optional[str] = None
    heartbeats: Optional[str] = None
    dlx_per_queue: Optional[bool] = False
    consumer_strategy: Optional[ConsumerStrategies] = ConsumerStrategies.AVAILABILITY

    class Config:
        env_prefix: str = "rabbitmq_tls_"
        case_sensitive: bool = False


@dataclass(init=False)
class NewRabbitMQSettings(BaseSettings):
    message_broker_connection_string: str

    class Config:
        case_sensitive: bool = False


class RabbitMQSettings:
    def __init__(self, dsn: str, settings: Dict[str, Any]) -> None:
        self._dsn = dsn
        self._settings = settings

    @property
    def dsn(self) -> str:
        return self._dsn

    @property
    def host(self) -> str:
        if (host := self._settings.get("host")) is None:
            raise RuntimeError("Please, provide RabbitMQ host!")

        return host

    @property
    def port(self) -> str:
        if (port := self._settings.get("port")) is None:
            raise RuntimeError("Please, provide RabbitMQ port!")

        return port

    @property
    def heartbeat(self) -> Optional[str]:
        return self._settings.get("heartbeat")

    @property
    def user(self) -> str:
        if (user := self._settings.get("user")) is None:
            raise RuntimeError("Please, provide RabbitMQ user!")

        return user

    @property
    def password(self) -> str:
        if (password := self._settings.get("password")) is None:
            raise RuntimeError("Please, provide RabbitMQ password!")

        return password

    @property
    def vhost(self) -> str:
        if (vhost := self._settings.get("vhost")) is None:
            raise RuntimeError("Please, provide RabbitMQ vhost!")

        return vhost

    @property
    def subject(self) -> str:
        if (subject := self._settings.get("subject")) is None:
            raise RuntimeError("Please, provide RabbitMQ subject!")

        return subject

    @property
    def ca_cert(self) -> str:
        if (ca_cert := self._settings.get("ca_cert")) is None:
            raise RuntimeError("Please, provide RabbitMQ CA certificate!")

        return ca_cert

    @property
    def client_cert(self) -> str:
        if (client_cert := self._settings.get("client_cert")) is None:
            raise RuntimeError("Please, provide RabbitMQ Client certificate!")

        return client_cert

    @property
    def client_key(self) -> str:
        if (client_key := self._settings.get("client_key")) is None:
            raise RuntimeError("Please, provide RabbitMQ Client key!")

        return client_key

    @property
    def dlx_per_queue(self) -> bool:
        return bool(self._settings.get("dlx_per_queue"))

    @property
    def consumer_strategy(self) -> ConsumerStrategies:
        return self._settings.get("consumer_strategy", ConsumerStrategies.AVAILABILITY)

    @property
    def ssl_options(self) -> Dict[str, Any]:
        return {
            "keyfile": self.client_key,
            "certfile": self.client_cert,
            "ca_certs": self.ca_cert,
            "server_hostname": self.subject,
            "cert_reqs": ssl.CERT_REQUIRED,
        }

    def _is_settings_provided(self) -> bool:
        return (
            self._settings.get("host") is not None
            and self._settings.get("port") is not None
            and self._settings.get("user") is not None
            and self._settings.get("password") is not None
            and self._settings.get("vhost") is not None
            and self._settings.get("subject") is not None
            and self._settings.get("ca_cert") is not None
            and self._settings.get("client_cert") is not None
            and self._settings.get("client_key") is not None
        )

    def _create_parameters_from_dsn(self) -> Dict[str, Any]:
        if not self.dsn.startswith(("amqp://", "amqps://")):
            raise ValueError("Invalid Rabbitmq connection string passed!")

        connection_data = urlparse(self.dsn)
        host_and_port = f"{connection_data.hostname}:{str(connection_data.port)}"
        vhost = connection_data.path.lstrip("/")

        if "@" not in self.dsn:  # that means we don't use authentication
            return {
                "host": host_and_port,
                "virtual_host": vhost if vhost else "/",
            }

        return {
            "host": host_and_port,
            "userid": connection_data.username,
            "password": connection_data.password,
            "virtual_host": vhost,
            "ssl": self._dsn.startswith("amqps"),
        }

    def make_parameters(self) -> Dict[str, Any]:
        if not self._is_settings_provided():
            return self._create_parameters_from_dsn()

        return {
            "host": f"{self.host}:{self.port}",
            "virtual_host": self.vhost,
            "userid": self.user,
            "password": self.password,
            "ssl": self.ssl_options,
            "heartbeat": self.heartbeat,
        }
