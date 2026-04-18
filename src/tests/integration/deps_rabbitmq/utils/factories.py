from contextlib import contextmanager
from contextvars import ContextVar
from typing import Callable, Optional
from unittest import mock

from deps_rabbitmq import RabbitMQClient, RabbitMQConsumer

from .constants import HOST, PORT

__all__ = ["make_client", "make_consumer", "set_envs"]


def make_client(user_context: ContextVar):
    dsn = f"amqp://{HOST}:{PORT}/"
    client = RabbitMQClient(dsn)
    client.user_context = user_context
    return client


def make_consumer(
    client: RabbitMQClient, channel: str, queue: str, callback: Optional[Callable] = None
) -> RabbitMQConsumer:
    callback = callback or (lambda *args, **kwargs: None)
    consumer = RabbitMQConsumer(client)
    consumer.subscribe(channels={channel}, queue=queue, handler=callback)
    consumer.subscribe_to_handlers()
    return consumer


@contextmanager
def set_envs(host, port):
    connection_string = f"amqp://{host}:{port}/"
    with mock.patch.dict("os.environ", {"MESSAGE_BROKER_CONNECTION_STRING": connection_string}):
        yield
